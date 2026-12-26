const $ = (selector) => document.querySelector(selector);
const API = "/api";

let mediaRecorder = null;
let chunks = [];
let recordedBlob = null;
let voiceProfileId = null;
const recordingDB = "obolo-offline";

function openRecordingDB() {
  return new Promise((resolve, reject) => {
    const request = indexedDB.open(recordingDB, 1);
    request.onupgradeneeded = () => {
      const db = request.result;
      if (!db.objectStoreNames.contains("recordings")) {
        db.createObjectStore("recordings", { keyPath: "id", autoIncrement: true });
      }
    };
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error);
  });
}

async function queueRecording(blob, payload) {
  const db = await openRecordingDB();
  await new Promise((resolve, reject) => {
    const transaction = db.transaction("recordings", "readwrite");
    transaction.objectStore("recordings").add({ blob, payload, queuedAt: new Date().toISOString() });
    transaction.oncomplete = resolve;
    transaction.onerror = () => reject(transaction.error);
  });
  db.close();
}

async function syncQueuedRecordings() {
  if (!navigator.onLine) return;
  const db = await openRecordingDB();
  const queued = await new Promise((resolve, reject) => {
    const transaction = db.transaction("recordings", "readonly");
    const request = transaction.objectStore("recordings").getAll();
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error);
  });
  for (const item of queued) {
    const form = new FormData();
    form.append("audio", item.blob, "elder-recording.webm");
    form.append("payload", JSON.stringify(item.payload));
    const response = await fetch(API + "/recordings", { method: "POST", body: form });
    if (!response.ok) continue;
    await new Promise((resolve, reject) => {
      const transaction = db.transaction("recordings", "readwrite");
      transaction.objectStore("recordings").delete(item.id);
      transaction.oncomplete = resolve;
      transaction.onerror = () => reject(transaction.error);
    });
  }
  db.close();
}

function showView(name) {
  document.querySelectorAll(".view").forEach((view) => view.hidden = true);
  $(`#${name}-view`).hidden = false;
  document.querySelectorAll(".tab-bar button").forEach((button) => {
    button.classList.toggle("active", button.dataset.view === name);
  });
  window.scrollTo({ top: 0, behavior: "smooth" });
}

async function api(path, options = {}) {
  const response = await fetch(API + path, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.detail || `Request failed: ${response.status}`);
  }
  return response.status === 204 ? null : response.json();
}

function offlineState() {
  const banner = $("#offline-banner");
  const update = () => banner.hidden = navigator.onLine;
  window.addEventListener("online", update);
  window.addEventListener("offline", update);
  update();
}

async function loadMeta() {
  const [meta, curriculum, stats] = await Promise.all([
    api("/meta"),
    api("/curriculum"),
    api("/stats"),
  ]);

  const dialects = Array.isArray(meta.dialects) ? meta.dialects : [];
  const topics = Array.isArray(meta.topics) ? meta.topics : [];
  const dialectOptions = dialects.map((item) =>
    `<option value="${item.code}">${item.name}</option>`
  ).join("");
  $("#dialect-select").innerHTML = dialectOptions;
  $("#record-dialect").innerHTML = dialectOptions;
  const topicOptions = topics.map((topic) =>
    `<option value="${topic}">${topic[0].toUpperCase() + topic.slice(1)}</option>`
  ).join("");
  $("#topic-select").innerHTML = topicOptions;
  $("#record-topic").innerHTML = topicOptions;

  const pendingWords = curriculum.words.slice(0, 8);
  $("#lesson-card").innerHTML = `
    <span class="lesson-meta">Ngo · Seed curriculum · ${curriculum.review_status}</span>
    <h3>Five starters for elder review</h3>
    ${pendingWords.slice(0, 5).map((word) => `
      <div class="word-row">
        <div><strong>${word.english}</strong><div class="lesson-meta">${word.topic}</div></div>
        <div class="lesson-meta">Obolo text pending review</div>
      </div>
    `).join("")}
  `;

  $("#community-stats").innerHTML = `
    <div class="stat"><strong>${stats.recordings}</strong>recordings</div>
    <div class="stat"><strong>${stats.with_transcript}</strong>reviewed transcripts</div>
    <div class="stat"><strong>6</strong>dialects supported</div>
    <div class="stat"><strong>50</strong>seed lesson entries</div>
  `;
}

function bindTabs() {
  document.querySelectorAll(".tab-bar button").forEach((button) => {
    button.addEventListener("click", () => showView(button.dataset.view));
  });
}

async function sendChat(event) {
  event.preventEventDefault?.();
  event.preventDefault();
  const input = $("#chat-input");
  const message = input.value.trim();
  if (!message) return;
  const messages = $("#chat-messages");
  messages.insertAdjacentHTML("beforeend", `<div class="bubble user"></div>`);
  messages.lastElementChild.textContent = message;
  input.value = "";

  try {
    const body = await api("/tutor/chat", {
      method: "POST",
      body: JSON.stringify({
        message,
        dialect: $("#dialect-select").value,
        topic: $("#topic-select").value,
        save_for_review: true,
      }),
    });
    messages.insertAdjacentHTML("beforeend", `<div class="bubble assistant"></div>`);
    messages.lastElementChild.textContent =
      `${body.answer}\n\n${body.adaptive_guidance}\nSocratic prompt: ${body.socratic_prompt}`;
  } catch (error) {
    messages.insertAdjacentHTML("beforeend", `<div class="bubble assistant"></div>`);
    messages.lastElementChild.textContent = `Could not reach the local tutor: ${error.message}`;
  }
  messages.scrollTop = messages.scrollHeight;
}

async function toggleRecording() {
  const button = $("#record-button");
  if (mediaRecorder && mediaRecorder.state === "recording") {
    mediaRecorder.stop();
    button.setAttribute("aria-pressed", "false");
    button.textContent = "Record";
    $("#record-status").textContent = "Processing recording...";
    return;
  }
  if (!navigator.mediaDevices?.getUserMedia) {
    $("#record-status").textContent = "Recording is not supported in this browser.";
    return;
  }
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    chunks = [];
    mediaRecorder = new MediaRecorder(stream);
    mediaRecorder.ondataavailable = (event) => {
      if (event.data.size) chunks.push(event.data);
    };
    mediaRecorder.onstop = () => {
      recordedBlob = new Blob(chunks, { type: mediaRecorder.mimeType || "audio/webm" });
      stream.getTracks().forEach((track) => track.stop());
      $("#record-status").textContent = "Recorded locally. Ready to save.";
      $("#save-recording").disabled = false;
    };
    mediaRecorder.start();
    button.setAttribute("aria-pressed", "true");
    button.textContent = "Stop";
    $("#record-status").textContent = "Recording...";
  } catch (error) {
    $("#record-status").textContent = `Microphone unavailable: ${error.message}`;
  }
}

async function saveRecording(event) {
  event.preventDefault();
  if (!recordedBlob) return;
  const form = new FormData();
  form.append("audio", recordedBlob, "elder-recording.webm");
  form.append("payload", JSON.stringify({
    title: $("#elder-prompt").textContent,
    description: "Community elder guided recording",
    speaker_name: $("#record-speaker").value,
    speaker_community: $("#record-village").value,
    speaker_role: "Elder",
    consenter_name: $("#record-speaker").value,
    acknowledged: true,
    store_recording: $("#record-store").checked,
    transcribe: true,
    include_in_search: !$("#community-only").checked,
    allow_future_training: false,
    allow_external_sharing: false,
    tk_labels: $("#community-only").checked ? ["TK_SS"] : ["TK_A"],
    notes: "",
    initial_transcript: "",
    dialect: $("#record-dialect").value,
    village: $("#record-village").value,
    topic: $("#record-topic").value,
    community_consent_id: $("#record-consent").value,
    payment_receipt_id: $("#record-payment").value,
    community_only: $("#community-only").checked,
  }));

  try {
    const response = await fetch(API + "/recordings", { method: "POST", body: form });
    if (!response.ok) throw new Error(`Server returned ${response.status}`);
    $("#record-status").textContent = "Saved to the community archive.";
  } catch (error) {
    await queueRecording(recordedBlob, JSON.parse(form.get("payload")));
    $("#record-status").textContent = "Saved locally for sync when internet returns.";
  }
  recordedBlob = null;
  $("#save-recording").disabled = true;
}

async function enrollVoice() {
  if (!$("#voice-confirm").checked) {
    $("#voice-status").textContent = "Own-voice consent is required.";
    return;
  }
  try {
    const body = await api("/voice/enroll", {
      method: "POST",
      body: JSON.stringify({
        learner_id: $("#voice-learner").value || "anonymous",
        consent_id: $("#voice-consent").value,
        consent_confirmed: true,
      }),
    });
    voiceProfileId = body.id;
    $("#voice-status").textContent = body.message;
    $("#voice-delete").hidden = false;
  } catch (error) {
    $("#voice-status").textContent = error.message;
  }
}

async function deleteVoice() {
  if (!voiceProfileId) return;
  try {
    await api(`/voice/${voiceProfileId}`, { method: "DELETE" });
    $("#voice-status").textContent = "Your voice profile was deleted.";
    $("#voice-delete").hidden = true;
  } catch (error) {
    $("#voice-status").textContent = error.message;
  }
}

async function showConsentTemplates() {
  const templates = await api("/consent/templates");
  alert(`${templates.community_agreement.title}\n${templates.individual_consent.title}\n${templates.payment_receipt.title}`);
}

document.addEventListener("DOMContentLoaded", () => {
  offlineState();
  window.addEventListener("online", () => syncQueuedRecordings().catch(() => {}));
  bindTabs();
  loadMeta().catch((error) => {
    $("#lesson-card").textContent = `Could not load the local curriculum: ${error.message}`;
  });
  $("#chat-form").addEventListener("submit", sendChat);
  $("#record-button").addEventListener("click", toggleRecording);
  $("#record-form").addEventListener("submit", saveRecording);
  $("#voice-enroll").addEventListener("click", enrollVoice);
  $("#voice-delete").addEventListener("click", deleteVoice);
  $("#download-consents").addEventListener("click", showConsentTemplates);
  if ("serviceWorker" in navigator) {
    navigator.serviceWorker.register("/service-worker.js").catch(() => {});
  }
});

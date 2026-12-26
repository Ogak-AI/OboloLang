# Copyright 2026 OboloLang contributors
# SPDX-License-Identifier: Apache-2.0
"""Community-agreement, individual-consent and payment templates."""

COMMUNITY_CONSENT = {
    "title": "Obolo Community Consent Agreement",
    "requirements": [
        "Approved by the Obolo community council",
        "Names the archive, council representative, and governing village or committee",
        "Defines public, community-only, and restricted uses",
        "Requires community approval before model training or public release",
        "Includes withdrawal and deletion procedures",
        "Payment never transfers ownership of language data",
    ],
}

ELDER_CONSENT = {
    "title": "Individual Speaker Consent Form",
    "requirements": [
        "Speaker or authorized representative gives explicit consent",
        "Dialect, village, topic, recording scope, and public/community-only choice are recorded",
        "Consent ID is linked to the audio and transcript",
        "The speaker may withdraw and request deletion",
        "No elder voice may be cloned without separate signed governance approval",
    ],
}

PAYMENT_RECEIPT = {
    "title": "Contributor Payment Receipt",
    "requirements": [
        "Receipt ID",
        "Contributor pseudonym or consent-approved public name",
        "Service, session date, amount, and payer",
        "Statement that payment compensates time only and does not transfer data ownership",
    ],
}


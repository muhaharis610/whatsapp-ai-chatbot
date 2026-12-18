# WhatsApp AI Chatbot for Lead Qualification

A WhatsApp chatbot demo that greets new enquiries, collects the customer's name, the service they need, and a preferred appointment time, then prepares a clean CRM record for the team.

> **Demo build.** This repository is a portfolio demo with fictional sample data. It shows the conversation logic, webhook handling, and CRM payload building. It is not a client case study and it does not claim client results. Connect your own WhatsApp number and CRM before using it for a real business.

## The problem

Many local businesses get enquiries on WhatsApp, but replies are slow when the team is busy, and the details from each chat are scattered. Customers wait, forget, or message a competitor instead.

## The solution

The chatbot replies straight away and asks one question at a time: name, service, preferred time. It confirms the details back to the customer, then builds a GoHighLevel style contact payload so the lead lands in the CRM with tags and custom fields, ready for follow up.

## Conversation flow

```mermaid
flowchart TD
    A[Customer sends a WhatsApp message] --> B[Bot greets and asks for name]
    B --> C[Bot asks which service they need]
    C --> D{Service recognised?}
    D -->|No| E[Bot lists the services and asks again]
    E --> C
    D -->|Yes| F[Bot asks for preferred day and time]
    F --> G[Bot confirms the details]
    G --> H{Customer confirms?}
    H -->|No| C
    H -->|Yes| I[Lead marked complete]
    I --> J[CRM contact payload built for GoHighLevel]
    J --> K[Team follows up during opening hours]
```

## Features

- Simple, testable state machine: name, service, preferred time, confirmation
- Service matching with natural synonyms, so "the tap is dripping" maps to leak repair
- WhatsApp Cloud API webhook parsing, including the verification handshake
- GoHighLevel style CRM payload builder with tags and custom fields
- Dry-run mode by default, so no real messages are sent while testing
- Fictional sample conversation and webhook payload
- Unit tests for the full qualification flow

## Repository structure

```text
.
├── README.md
├── app/
│   ├── __init__.py
│   ├── chatbot.py
│   └── main.py
├── examples/
│   ├── sample-conversation.md
│   └── sample-webhook-payload.json
├── tests/
│   └── test_chatbot.py
├── .env.example
└── LICENSE
```

## Sample conversation

```text
Customer: Hi
Bot:      Hi, thanks for messaging us. I can help you book a visit.
          What is your name?
Customer: Alex Example
Bot:      Thanks Alex Example. What do you need help with?
Customer: I have a leak under the sink
Bot:      Got it. What day and time suits you best for a visit?
Customer: Friday morning
Bot:      Let me confirm: Alex Example, leak repair, Friday morning.
          Is that correct? Reply yes or no.
Customer: yes
Bot:      Perfect, thank you. The team will confirm your appointment
          here during opening hours.
```

The full fictional example is in `examples/sample-conversation.md`.

## Setup

No third-party packages are needed. Python 3.10 or newer is enough.

```bash
cp .env.example .env
python3 -m app.main
```

The server listens on `http://localhost:8080/webhook`. Test it with the fictional sample payload:

```bash
curl -X POST http://localhost:8080/webhook \
  -H "Content-Type: application/json" \
  --data @examples/sample-webhook-payload.json
```

The response shows the bot reply, the session state, and, once the lead is complete, the CRM payload that would be sent. Dry-run mode is on by default (`DRY_RUN=true`).

To connect a real WhatsApp number, point your WhatsApp Cloud API webhook at this server, set `WHATSAPP_VERIFY_TOKEN` to the token you entered in the Meta app settings, and add your access token and phone number ID from `.env.example`. Sessions are kept in memory in this demo, so use a database or Redis for production.

### Run the tests

```bash
python3 -m unittest discover -s tests -v
```

## Safety notes

- Never commit real access tokens. Use `.env` locally and keep it out of git.
- The sample conversation and payload use fictional data only.
- The bot never promises a confirmed appointment. The team confirms it.
- Follow WhatsApp messaging policies and get consent before sending marketing messages.

## Author

Built by **Muhammad Haris**, AI Automation Developer working with AI voice agents, GoHighLevel CRM, and n8n.

- LinkedIn: https://www.linkedin.com/in/muhammad-haris-009090235/
- Upwork: https://www.upwork.com/freelancers/automatewithharis
- GitHub: https://github.com/muhaharis610

## Licence

MIT. See `LICENSE`.

# Gmail

```json
{
  "name": "Gmail",
  "slug": "gmail",
  "url": "https://composio.dev/toolkits/gmail",
  "markdown_url": "https://composio.dev/toolkits/gmail.md",
  "logo_url": "https://logos.composio.dev/api/gmail",
  "categories": [
    "collaboration & communication"
  ],
  "is_composio_managed": true,
  "updated_at": "2026-12-15T06:42:17.733Z"
}
```

![Gmail logo](https://logos.composio.dev/api/gmail)

## Description

Securely connect your AI agents and chatbots (Claude, ChatGPT, Cursor, etc) with Gmail MCP or direct API to read, send, search, and label emails through natural language.

## Summary

Gmail is Google's business email service in Google Workspace, with built-in spam, phishing and malware protection.
Teams use it to search, label and answer mail fast and keep work conversations in one secure inbox.

## Categories

- collaboration & communication

## Toolkit Details

- Tools: 61
- Triggers: 2
- Managed auth: Managed by Composio

## Images

- Logo: https://logos.composio.dev/api/gmail

## Authentication

- **Oauth2**
  - Type: `oauth2`
  - Description: Oauth2 authentication for Gmail.
  - Setup:
    - Configure Oauth2 credentials for Gmail.
    - Use the credentials when creating an auth config in Composio.

## Suggested Prompts

- Summarize unread emails from this morning
- Create draft replies to urgent messages
- Fetch contact details for recent senders
- Add 'Follow Up' label to flagged emails

## Official Gmail MCP Server vs Composio Gmail MCP

| Capability | Official Gmail MCP Server | Composio Gmail MCP |
| --- | --- | --- |
| Read vs. Write | Read and write, including sending and organization changes | Read and write, including outbound communication and mailbox administration |
| Tool Coverage | 30 tools on `/mcp/v1` and 25 on `/mcp/v1self` across thread and message search, drafts, compose, send, reply, forward, labels, filters, spam, trash, and sensitive labels | 61 tools across thread and message retrieval, drafts, sending, replies, forwards, labels, filters, attachments, contacts and People, forwarding settings, send-as aliases, POP/IMAP, vacation settings, S/MIME, CSE, 2 triggers, plus `Proxy Execute` for any raw Gmail API endpoint |
| Inbox & Settings Access | OAuth scopes and Workspace admin policy govern access; sensitive actions can require user confirmation, and permanent deletion is blocked for third-party agents | Connected user OAuth or service-to-service OAuth can reach permitted mailbox data, settings, and account configuration, with session policies limiting what agents can touch |
| Auth & Permissions | OAuth 2.0 with a Google Cloud project, Gmail API and Gmail MCP API enabled, consent screen, scopes, and an agent-marked OAuth client | Composio-managed OAuth, bring-your-own OAuth, or service-to-service OAuth; automatic token refresh; separate connections per user or environment |
| Cross-App Workflows | Gmail only, with separate Google Workspace MCP servers for other Google apps | One endpoint across Gmail and 2,000+ apps, including Slack, Salesforce, Google Sheets, Jira, Zendesk, and Stripe |
| Security & Governance | Workspace controls for OAuth app access, user review policies, agent attribution, DLP, audit logging, and admin policy blocks | SOC 2 Type II and ISO/IEC 27001:2022, audit logs, Composio Firewall for prompt-injection screening, and BYOC on Enterprise |
| Pricing & Credits | Standard Tier is enabled at no cost with 5,000 requests per day per project per product; Scaled Tier requires billing and starts charging Gmail MCP usage from the first successful 2xx request on April 1, 2027 | Free Hobby tier with 100,000 tool calls a month, up to 20,000 on Composio-managed apps, 50,000 trigger events, up to 10,000 on managed apps, 3 team members, and $2 in Instant Tool credits |

## Cross-App Gmail Workflows

### Inbox-to-CRM Follow-Up Triage

Apps: Gmail, Salesforce, Slack, Google Calendar

```text
Review today's unread sales emails in Gmail, identify replies that need account owner action, update the matching Salesforce opportunity with next steps, draft a customer response, and post a short summary in the sales Slack channel.
```

What the agent handles: Reads and groups inbox replies, matches them to CRM records, writes structured Salesforce notes, prepares a Gmail draft, and notifies the right team channel.

### Support Escalation from Customer Email

Apps: Gmail, Zendesk, Linear, Slack

```text
Scan the support mailbox for the last 24 hours of bug reports, create or update Zendesk tickets, file Linear issues for new product defects, attach the relevant Gmail thread context, and alert #support-escalations in Slack.
```

What the agent handles: Turns mailbox evidence into support and engineering records, deduplicates against existing tickets, and posts a concise escalation summary for responders.

### Finance Mailbox Reconciliation

Apps: Gmail, Stripe, Google Sheets, Google Drive

```text
Find invoice, receipt, and payment emails from this week, match them to Stripe payments, save attachments to the right Google Drive folder, and update our Google Sheets reconciliation tracker with status and links.
```

What the agent handles: Pulls Gmail attachments and metadata, checks payment status in Stripe, files documents, and writes the final reconciliation rows for finance review.

## Gmail Auth & Governance

### Auth & Setup

Connect Gmail with Composio-managed OAuth, or bring your own OAuth 2.0 or service-to-service OAuth credentials. Composio stores and refreshes tokens for the connected account.

- **Access & Scope:** Choose Gmail scopes for reading, composing, modifying, and basic settings. Service accounts with domain-wide delegation can impersonate users only where a Workspace administrator permits it.
- **Multi-Account / Environment:** Keep separate Gmail connections for individual inboxes, test accounts, production tenants, and service-to-service access. Agents receive the token for the selected connection at run time.
- **Setup Gotcha:** For Google's official server, use the same Google Cloud project for the OAuth client and the enabled Gmail API and Gmail MCP API, and mark the user-delegated OAuth client as `Use this client for an AI-powered agent`. Sensitive or restricted Gmail scopes can require Google OAuth verification and, in some cases, a security assessment.

- [Setup docs](https://docs.composio.dev/toolkits/gmail)

### Write Safety & Approvals

Composio gives agents Gmail write actions such as sending mail, replying, forwarding, creating or updating drafts, creating filters, changing labels, deleting or trashing threads, updating forwarding and send-as settings, changing vacation replies, and updating contacts.

- **Read-Only Mode:** Use `tags={"disable": ["createHint", "updateHint", "destructiveHint"]}` for inbox research agents, and turn off `Proxy Execute` because tag filters do not cover it.
- **Scoped Allowlists:** Limit each session to named tools such as `Fetch emails`, `Fetch message by message ID`, `List threads`, and `Get Gmail attachment` when the agent only needs to inspect mail.
- **Human Approval:** Route higher-impact actions such as `Send Email`, `Forward email message`, `Batch delete Gmail messages`, `Delete label from account (permanent)`, and forwarding changes through human approval before execution.

Read-only policy:

```python
session = composio.sessions.create(
    user_id="user_123",
    tags={"disable": ["createHint", "updateHint", "destructiveHint"]},
)
```

### Data Security & Privacy

Gmail holds business conversations, message bodies, headers, recipients, senders, drafts, attachments, labels, filters, routing settings, contacts, and mailbox configuration. One OAuth connection can reach the connected user's mailbox, or, with domain-wide delegation, admin-approved Workspace mailboxes through impersonation.

- **Least-Privilege Access:** Request only the Gmail scopes each workflow needs, and keep sending, filter, forwarding, settings, and destructive tools out of general-purpose agents. Per-tool allowlists give another boundary after OAuth consent.
- **Isolated Token Vault:** OAuth credentials stay encrypted at rest with AES-256 on Composio's servers and are injected server-side, so your LLM never sees raw tokens.
- **Data Retention Controls:** The per-project "Don't store data" setting reduces what Composio stores, and Zero Data Retention, a Pro add-on included on Enterprise, keeps Gmail payloads and attachments out of execution logs. Your model provider and any downstream apps keep their own retention terms.
- **Logs & Audit Trail:** Tool-call logs show which Gmail tools agents ran, and audit logs record administrative changes such as new connections and policy updates.
- **Prompt-Injection Screening:** Mail from customers, vendors, and newsletters is untrusted text. With the `prompt_injection_check` hook enabled, Composio Firewall screens tool results for hidden instructions before your model reads them, as a Pro add-on included on Enterprise.
- **Compliance & Deployment:** SOC 2 Type II and ISO/IEC 27001:2022, with reports and DPAs in the Trust Center. BYOC on Enterprise runs Composio in your own cloud account.

- [View Trust Center](https://trust.composio.dev)

## Supported Tools

| Tool slug | Name | Description |
|---|---|---|
| `GMAIL_ADD_LABEL_TO_EMAIL` | Modify email labels | Adds and/or removes specified Gmail labels for a message; ensure `message_id` and all `label_ids` are valid (use 'listLabels' for custom label IDs). |
| `GMAIL_BATCH_DELETE_MESSAGES` | Batch delete Gmail messages | Permanently deletes multiple Gmail messages by ID, bypassing Trash. A successful request does not confirm individual messages existed or were deleted. |
| `GMAIL_BATCH_MODIFY_MESSAGES` | Batch modify Gmail messages | Adds or removes labels on up to 1,000 Gmail messages in one request, supporting operations such as archiving and marking messages read or unread. A successful response confirms request acceptance, not individual message status. |
| `GMAIL_CREATE_EMAIL_DRAFT` | Create email draft | Creates a Gmail draft with optional recipients, subject, plain or HTML body, attachments, and threading. When a requested thread cannot be fetched, the draft is created without threading; a provided subject is used instead of the thread subject. |
| `GMAIL_CREATE_FILTER` | Create Gmail filter | Tool to create a new Gmail filter with specified criteria and actions. Use when the user wants to automatically organize incoming messages based on sender, subject, size, or other criteria. Note: you can only create a maximum of 1,000 filters per account. |
| `GMAIL_CREATE_LABEL` | Create label | Creates a Gmail label and returns its label ID. For nested labels, it may create missing parent labels; on a name conflict it attempts to return the existing matching label. |
| `GMAIL_DELETE_DRAFT` | Delete Draft | Permanently deletes a specific Gmail draft using its ID with no recovery possible; verify the correct `draft_id` and obtain explicit user confirmation before calling. Ensure the draft exists and the user has necessary permissions for the given `user_id`. |
| `GMAIL_DELETE_FILTER` | Delete Gmail filter | Tool to permanently delete a Gmail filter by its ID. Use when you need to remove an existing email filtering rule. |
| `GMAIL_DELETE_LABEL` | Delete label from account (permanent) | Permanently DELETES a user-created Gmail label from the account (not from a message). WARNING: This action DELETES the label definition itself, removing it from all messages. System labels (INBOX, SENT, UNREAD, etc.) cannot be deleted. To add/remove labels from specific messages, use GMAIL_ADD_LABEL_TO_EMAIL action instead. |
| `GMAIL_DELETE_MESSAGE` | Delete message | Permanently deletes a specific email message by its ID from a Gmail mailbox; for `user_id`, use 'me' for the authenticated user or an email address to which the authenticated user has delegated access. |
| `GMAIL_DELETE_THREAD` | Delete thread | Tool to immediately and permanently delete a specified thread and all its messages. This operation cannot be undone. Use threads.trash instead for reversible deletion. |
| `GMAIL_FETCH_EMAILS` | Fetch emails | Lists Gmail messages with query and label filtering, pagination, and optional message details. Individual detail fetches returning 404, 429, or 503 are skipped, so a page can contain fewer messages than the list result. |
| `GMAIL_FETCH_MESSAGE_BY_MESSAGE_ID` | Fetch message by message ID | Fetches a Gmail message by its message ID in the requested format and returns formatted message details. Available fields depend on the format. |
| `GMAIL_FETCH_MESSAGE_BY_THREAD_ID` | Fetch Message by Thread ID | Retrieves messages from an accessible Gmail thread by thread ID, returning thread details and a messages array. Message order is not guaranteed; use messageTimestamp to identify oldest or newest messages and labelIds to filter drafts. |
| `GMAIL_FORWARD_MESSAGE` | Forward email message | Forwards an existing Gmail message to specified recipients, with optional additional text. The tool copies original message parts into a new message, but may alter MIME structure and attachment metadata. |
| `GMAIL_GET_ATTACHMENT` | Get Gmail attachment | Retrieves a Gmail message attachment by message and attachment IDs and returns a downloadable file using the supplied filename. |
| `GMAIL_GET_AUTO_FORWARDING` | Get Auto-Forwarding Settings | Tool to get the auto-forwarding setting for the specified account. Use when you need to retrieve the current auto-forwarding configuration including enabled status, forwarding email address, and message disposition. |
| `GMAIL_GET_CONTACTS` | Get contacts | Lists saved Google contacts with selectable fields and pagination, optionally including Other Contacts. Other Contacts are fetched on the first page; endpoint failures can result in partial results, and contact records may be sparse. |
| `GMAIL_GET_DRAFT` | Get Draft | Retrieves a single Gmail draft by its ID. Use this to fetch and inspect draft content before sending via GMAIL_SEND_DRAFT. The format parameter controls the level of detail returned. |
| `GMAIL_GET_FILTER` | Get Gmail filter | Tool to retrieve a specific Gmail filter by its ID. Use when you need to inspect the criteria and actions of an existing filter. |
| `GMAIL_GET_LABEL` | Get label details | Gets details for a specified Gmail label. Use this to retrieve label information including name, type, visibility settings, message/thread counts, and color. |
| `GMAIL_GET_LANGUAGE_SETTINGS` | Get Language Settings | Tool to retrieve the language settings for a Gmail user. Use when you need to determine the display language preference for the authenticated user or a specific Gmail account. |
| `GMAIL_GET_PEOPLE` | Get People | Retrieves a person's details by resource name or lists the authenticated user's Other Contacts, using a field mask to select the information returned. Other Contacts can be paginated and queried using a sync token for changes since a previous sync. |
| `GMAIL_GET_PROFILE` | Get Profile | Retrieves Gmail profile information (email address, aggregate messagesTotal/threadsTotal, historyId) for a user. messagesTotal counts individual emails; threadsTotal counts conversations; neither is per-label — use GMAIL_FETCH_EMAILS with label filters for label-specific counts. The returned historyId seeds incremental sync via GMAIL_LIST_HISTORY; if historyIdTooOld is returned, rescan with GMAIL_FETCH_EMAILS before resuming. Response may be wrapped under a top-level data field; unwrap before reading fields. A successful call confirms mailbox connectivity but not full mailbox access if granted scopes are narrow. Use the returned email address to dynamically identify the authenticated account rather than hard-coding it. |
| `GMAIL_GET_VACATION_SETTINGS` | Get Vacation Settings | Tool to retrieve vacation responder settings for a Gmail user. Use when you need to check if out-of-office auto-replies are configured and view their content. |
| `GMAIL_IMPORT_MESSAGE` | Import message | Tool to import a message into the user's mailbox with standard email delivery scanning and classification. Use when you need to add an existing email to a Gmail account without sending it through SMTP. This method doesn't perform SPF checks, so it might not work for some spam messages. |
| `GMAIL_INSERT_MESSAGE` | Insert message into mailbox | Tool to insert a message into the user's mailbox similar to IMAP APPEND. Use when you need to add an email directly to a mailbox bypassing most scanning and classification. This does not send a message. |
| `GMAIL_LIST_CSE_IDENTITIES` | List CSE identities | Lists a page of client-side encrypted identities and their key-pair associations. A response indicating that CSE is not enabled is returned as an empty list. |
| `GMAIL_LIST_CSE_KEYPAIRS` | List CSE key pairs | Lists a page of client-side encryption key pairs, including public keys and enablement states. A response indicating that CSE is not enabled is returned as an empty list. |
| `GMAIL_LIST_DRAFTS` | List Drafts | Retrieves a paginated list of email drafts from a user's Gmail account. Use verbose=true to get full draft details including subject, body, sender, and timestamp. Draft ordering is non-guaranteed; iterate using page_token until it is absent to retrieve all drafts. Newly created drafts may not appear immediately. Rapid calls may trigger 403 userRateLimitExceeded or 429 errors; apply exponential backoff (1s, 2s, 4s) before retrying. |
| `GMAIL_LIST_FILTERS` | List Gmail filters | Tool to list all Gmail filters (rules) in the mailbox. Use for security audits to detect malicious filter rules or before creating new filters to avoid duplicates. |
| `GMAIL_LIST_FORWARDING_ADDRESSES` | List forwarding addresses | Tool to list all forwarding addresses for the specified Gmail account. Use when you need to retrieve the email addresses that are allowed to be used for forwarding messages. |
| `GMAIL_LIST_HISTORY` | List Gmail history | Lists Gmail mailbox change history since a known history ID for incremental sync, with optional label and history-type filters and pagination. An empty history list means no records matched the request, not necessarily that no mailbox changes occurred. |
| `GMAIL_LIST_LABELS` | List Gmail labels | Retrieves all system and user-created labels for a Gmail account in a single unpaginated response. Primary use: obtain internal label IDs (e.g., 'Label_123') required by other Gmail tools — display names cannot be used as label identifiers and cause silent failures or errors. System labels (INBOX, UNREAD, SPAM, TRASH, etc.) are case-sensitive and must be used exactly as returned; INBOX, SPAM, and TRASH are read-only and cannot be added/removed via label modification tools. The Gmail search 'label:' operator accepts display names, but label_ids parameters in tools like GMAIL_FETCH_EMAILS require internal IDs from this tool — mixing conventions yields zero results silently. Do not hardcode label IDs across sessions; refresh via this tool on conflict errors. |
| `GMAIL_LIST_SEND_AS` | List send-as aliases | Lists the send-as aliases for a Gmail account, including the primary address and custom 'from' aliases. Use when you need to retrieve available sending addresses for composing emails. |
| `GMAIL_LIST_SMIME_INFO` | List S/MIME configs | Lists S/MIME certificate configurations for a specified Gmail send-as alias. If Gmail reports that the feature is not enabled, returns an empty list with S/MIME marked disabled. |
| `GMAIL_LIST_THREADS` | List threads | Retrieves a list of email threads from a Gmail account, identified by `user_id` (email address or 'me'), supporting filtering and pagination. Spam and trash are excluded by default unless explicitly targeted via `label:spam` or `label:trash` in the query. |
| `GMAIL_MODIFY_THREAD_LABELS` | Modify thread labels | Adds or removes specified existing label IDs from a Gmail thread, affecting all its messages; ensure the thread ID is valid. To modify a single message only, use a message-level tool instead. |
| `GMAIL_MOVE_THREAD_TO_TRASH` | Trash thread | Moves the specified thread to the trash. Any messages that belong to the thread are also moved to the trash. |
| `GMAIL_MOVE_TO_TRASH` | Move to Trash | Moves an existing, non-deleted email message to the trash for the specified user. Trashed messages are recoverable and still count toward storage quota until purged. Prefer this over GMAIL_BATCH_DELETE_MESSAGES when recovery may be needed. For bulk operations, use GMAIL_BATCH_MODIFY_MESSAGES or GMAIL_BATCH_DELETE_MESSAGES instead of repeated calls to this tool. |
| `GMAIL_PATCH_LABEL` | Patch Label | Patches the specified user-created label. System labels (e.g., INBOX, SENT, SPAM) cannot be modified and will be rejected. |
| `GMAIL_PATCH_SEND_AS` | Patch send-as alias | Patches a Gmail send-as alias, including its display name, reply-to address, signature, default status, or SMTP configuration. This tool declares support for service-account OAuth, not standard OAuth. |
| `GMAIL_REPLY_TO_THREAD` | Reply to email thread | Sends a reply to a Gmail thread using a Re: subject and quoting the latest delivered message. Draft messages are ignored because their Message-IDs have not reached recipients. Requires a thread ID and at least one recipient, and supports optional file attachments. |
| `GMAIL_SEARCH_PEOPLE` | Search People | Searches saved contacts and optionally Other Contacts by query, returning matching person records. When both sources are requested, results may be partial if one search fails. |
| `GMAIL_SEND_DRAFT` | Send Draft | Sends an existing Gmail draft immediately to the recipients already in its To, Cc, and Bcc headers. The draft's recipients and content cannot be changed by this action; confirm them before sending. |
| `GMAIL_SEND_EMAIL` | Send Email | Sends an email immediately through Gmail to specified To, Cc, or Bcc recipients, with a subject or body and optional attachments. Supports plain text or HTML and may append the configured Gmail signature; attachments are limited to 20 MiB in total before encoding. |
| `GMAIL_SETTINGS_GET_IMAP` | Get IMAP Settings | Retrieves the IMAP settings for a Gmail user account, including whether IMAP is enabled, auto-expunge behavior, expunge behavior, and maximum folder size. |
| `GMAIL_SETTINGS_GET_POP` | Get POP settings | Tool to retrieve POP settings for a Gmail account. Use when you need to check the current POP configuration including access window and message disposition. |
| `GMAIL_SETTINGS_SEND_AS_GET` | Get send-as alias | Tool to retrieve a specific send-as alias configuration for a Gmail user. Use when you need to get details about a send-as email address including display name, signature, SMTP settings, and verification status. Fails with HTTP 404 if the specified address is not a member of the send-as collection. |
| `GMAIL_STOP_WATCH` | Stop watch notifications | Tool to stop receiving push notifications for a Gmail mailbox. Use when you need to disable watch notifications previously set up via the watch endpoint. |
| `GMAIL_UNTRASH_MESSAGE` | Untrash Message | Tool to remove a message from trash in Gmail. Use when you need to restore a previously trashed email message. |
| `GMAIL_UNTRASH_THREAD` | Untrash thread | Tool to remove a thread from trash in Gmail. Use when you need to restore a deleted thread and its messages. |
| `GMAIL_UPDATE_CONTACT` | Update Google Contact | Replace selected fields on an existing saved Google contact. |
| `GMAIL_UPDATE_DRAFT` | Update draft | Updates a Gmail draft by ID by replacing its message. The tool reads the existing draft to preserve omitted recipients, subject, body, sender, and attachments. Supplying `attachment` replaces the existing attachments. |
| `GMAIL_UPDATE_IMAP_SETTINGS` | Update IMAP settings | Tool to update IMAP settings for a Gmail account. Use when you need to modify IMAP configuration such as enabling/disabling IMAP, setting auto-expunge behavior, or configuring folder size limits. |
| `GMAIL_UPDATE_LABEL` | Update Label | Updates an existing Gmail label's name, visibility settings, or color to help organize the mailbox. Color is available for user labels and requires both a background and text color from Gmail's supported palette. |
| `GMAIL_UPDATE_LANGUAGE_SETTINGS` | Update Language Settings | Tool to update the language settings for a Gmail user. Use when you need to change the display language preference for the authenticated user or a specific Gmail account. The returned displayLanguage may differ from the requested value if Gmail selects a close variant. |
| `GMAIL_UPDATE_POP_SETTINGS` | Update POP settings | Tool to update POP settings for a Gmail account. Use when you need to configure POP access window or message disposition behavior. |
| `GMAIL_UPDATE_SEND_AS` | Update send-as alias | Updates a Gmail send-as alias, including its display name, signature, reply-to address, or SMTP settings; Gmail sanitizes HTML signatures before saving. The tool declares support for service-account OAuth, not standard OAuth; non-primary addresses require domain-wide delegation. |
| `GMAIL_UPDATE_VACATION_SETTINGS` | Update Vacation Settings | Tool to update vacation responder settings for a Gmail user. Use when you need to configure out-of-office auto-replies. |
| `GMAIL_WHO_AM_I` | Who Am I | Return the identity (email, name) of the connected Gmail account. |

## Supported Triggers

| Trigger slug | Name | Description |
|---|---|---|
| `GMAIL_EMAIL_SENT_TRIGGER` | Email Sent | Triggers when a Gmail message is sent by the authenticated user. It polls the 'SENT' label and emits metadata including sender, recipients, subject, timestamp, and thread ID. |
| `GMAIL_NEW_GMAIL_MESSAGE` | New Gmail Message Received Trigger | Triggers when a new message is received in Gmail. |

## Installation and MCP Setup

### Path 1: SDK Installation

#### Path 1, Step 1: Install Composio

Install the Composio SDK, the OpenAI provider, and the OpenAI SDK
```python
pip install composio composio_openai openai
```

```typescript
npm install @composio/core @composio/openai openai
```

#### Path 1, Step 2: Create a Composio session

Initialize Composio with the OpenAI Responses provider and create a session scoped to Gmail
```python
import json
from openai import OpenAI
from composio import Composio
from composio_openai import OpenAIResponsesProvider

composio = Composio(provider=OpenAIResponsesProvider())
client = OpenAI()

session = composio.create(user_id="your-user-id", toolkits=["gmail"])
tools = session.tools()
```

```typescript
import OpenAI from "openai";
import { Composio } from "@composio/core";
import { OpenAIResponsesProvider } from "@composio/openai";

const composio = new Composio({ provider: new OpenAIResponsesProvider() });
const client = new OpenAI();

const session = await composio.create("your-user-id", { toolkits: ["gmail"] });
const tools = await session.tools();
```

#### Path 1, Step 3: Run Gmail tools with your agent

Send a request, execute the Gmail tool calls through the session, and print the final answer
```python
response = client.responses.create(
    model="gpt-5.6-sol",
    tools=tools,
    input=[{"role": "user", "content": "Summarize unread emails from this morning"}],
)

while True:
    tool_calls = [o for o in response.output if o.type == "function_call"]
    if not tool_calls:
        break
    results = composio.provider.handle_tool_calls(response=response, session=session)
    response = client.responses.create(
        model="gpt-5.6-sol",
        tools=tools,
        previous_response_id=response.id,
        input=[
            {"type": "function_call_output", "call_id": call.call_id, "output": json.dumps(results[i])}
            for i, call in enumerate(tool_calls)
        ],
    )

print(response.output_text)
```

```typescript
let response = await client.responses.create({
  model: "gpt-5.6-sol",
  tools,
  input: [{ role: "user", content: "Summarize unread emails from this morning" }],
});

while (response.output.some((o) => o.type === "function_call")) {
  const outputs = await composio.provider.handleToolCalls(session, response.output);
  response = await client.responses.create({
    model: "gpt-5.6-sol",
    tools,
    previous_response_id: response.id,
    input: outputs,
  });
}

console.log(response.output_text);
```

### Path 2: MCP Server Setup

#### Path 2, Step 1: Install Composio

Install the Composio SDK and your agent framework
```python
pip install composio claude-agent-sdk
```

```typescript
npm install @composio/core ai @ai-sdk/mcp @ai-sdk/openai
```

#### Path 2, Step 2: Create a session with MCP enabled

Create a session scoped to Gmail and read its MCP URL and headers
```python
from composio import Composio

composio = Composio()
session = composio.create(user_id="your-user-id", toolkits=["gmail"], mcp=True)
```

```typescript
import { Composio } from "@composio/core";

const composio = new Composio();
const { mcp } = await composio.create("your-user-id", {
  toolkits: ["gmail"],
  mcp: true,
});
```

#### Path 2, Step 3: Connect your agent to the MCP server

Pass the session's MCP URL and headers to your agent and run a Gmail request
```python
import asyncio
from claude_agent_sdk import ClaudeSDKClient, ClaudeAgentOptions, AssistantMessage, TextBlock

options = ClaudeAgentOptions(
    mcp_servers={
        "composio": {
            "type": "http",
            "url": session.mcp.url,
            "headers": session.mcp.headers,
        }
    },
    system_prompt="You are a helpful assistant with access to Gmail tools.",
    tools=[],
    allowed_tools=["mcp__composio__*"],
)

async def main():
    async with ClaudeSDKClient(options=options) as client:
        await client.query("Summarize unread emails from this morning")
        async for message in client.receive_response():
            if isinstance(message, AssistantMessage):
                for block in message.content:
                    if isinstance(block, TextBlock):
                        print(block.text)

asyncio.run(main())
```

```typescript
import { createMCPClient } from "@ai-sdk/mcp";
import { openai } from "@ai-sdk/openai";
import { generateText, stepCountIs } from "ai";

const client = await createMCPClient({
  transport: { type: "http", url: mcp.url, headers: mcp.headers },
});

const { text } = await generateText({
  model: openai("gpt-5.6-sol"),
  tools: await client.tools(),
  prompt: "Summarize unread emails from this morning",
  stopWhen: stepCountIs(10),
});

console.log(text);
await client.close();
```

## Why Use Composio?

### 1. AI Native Gmail Integration

- Supports both Gmail MCP and direct API based integrations
- Structured, LLM-friendly schemas for reliable tool execution
- Rich coverage for reading, writing, and querying your Gmail data

### 2. Managed Auth

- Built-in OAuth handling with automatic token refresh and rotation
- Central place to manage, scope, and revoke Gmail access
- Per user and per environment credentials instead of hard-coded keys

### 3. Agent Optimized Design

- Tools are tuned using real error and success rates to improve reliability over time
- Comprehensive execution logs so you always know what ran, when, and on whose behalf

### 4. Enterprise Grade Security

- Fine-grained RBAC so you control which agents and users can access Gmail
- Scoped, least privilege access to Gmail resources
- Full audit trail of agent actions to support review and compliance

## Use Gmail with any AI Agent Framework

Choose a framework you want to connect Gmail with:

- [Claude Code](https://composio.dev/toolkits/gmail/framework/claude-code)
- [Cursor](https://composio.dev/toolkits/gmail/framework/cursor)
- [ChatGPT](https://composio.dev/toolkits/gmail/framework/chatgpt)
- [Claude Cowork](https://composio.dev/toolkits/gmail/framework/claude-cowork)
- [Antigravity](https://composio.dev/toolkits/gmail/framework/antigravity)
- [OpenAI Agents SDK](https://composio.dev/toolkits/gmail/framework/open-ai-agents-sdk)
- [Claude Agent SDK](https://composio.dev/toolkits/gmail/framework/claude-agents-sdk)
- [Grok Bot](https://composio.dev/toolkits/gmail/framework/grok-bot)
- [Muse](https://composio.dev/toolkits/gmail/framework/muse)
- [Codex](https://composio.dev/toolkits/gmail/framework/codex)
- [Kimi Code](https://composio.dev/toolkits/gmail/framework/kimi)
- [Grok Build](https://composio.dev/toolkits/gmail/framework/grok-build)
- [VS Code](https://composio.dev/toolkits/gmail/framework/vscode)
- [OpenCode](https://composio.dev/toolkits/gmail/framework/opencode)
- [OpenClaw](https://composio.dev/toolkits/gmail/framework/openclaw)
- [Hermes](https://composio.dev/toolkits/gmail/framework/hermes-agent)
- [Pi](https://composio.dev/toolkits/gmail/framework/pi-agent)
- [DeepSeek Harness](https://composio.dev/toolkits/gmail/framework/deepseek)
- [CLI](https://composio.dev/toolkits/gmail/framework/cli)
- [Google ADK](https://composio.dev/toolkits/gmail/framework/google-adk)
- [LangChain](https://composio.dev/toolkits/gmail/framework/langchain)
- [Vercel AI SDK](https://composio.dev/toolkits/gmail/framework/ai-sdk)
- [Mastra AI](https://composio.dev/toolkits/gmail/framework/mastra-ai)
- [CrewAI](https://composio.dev/toolkits/gmail/framework/crew-ai)

## Related Toolkits

- [Outlook](https://composio.dev/toolkits/outlook) - Microsoft Outlook is the email and calendar app in Microsoft 365, with contacts and tasks in one place. It helps teams handle busy inboxes, schedule meetings across time zones and keep client conversations organized.
- [Slack](https://composio.dev/toolkits/slack) - Slack is a channel-based messaging platform for teams and organizations. It helps people collaborate in real time, share files, and connect all their tools in one place.
- [Gong](https://composio.dev/toolkits/gong) - Gong is a revenue intelligence platform that records and analyzes customer calls, emails and deals. It helps sales leaders, RevOps and reps spot deal risk, coach teams and forecast from real buyer conversations.
- [Microsoft teams](https://composio.dev/toolkits/microsoft_teams) - Microsoft Teams is the collaboration app in Microsoft 365 for chat, channels, online meetings and shared files. It gives teams one place to discuss work, meet and keep project conversations and decisions easy to find.
- [Slackbot](https://composio.dev/toolkits/slackbot) - Slackbot is a conversational automation tool for Slack that handles reminders, notifications, and automated responses. It boosts team productivity by streamlining onboarding, answering FAQs, and managing timely alerts—all right inside Slack.
- [2chat](https://composio.dev/toolkits/_2chat) - 2chat is an API platform for WhatsApp and multichannel text messaging. It streamlines chat automation, group management, and real-time messaging for developers.
- [2Chat MCP](https://composio.dev/toolkits/_2chat_mcp) - 2Chat MCP is a hosted messaging service for WhatsApp, SMS, voice numbers, contacts, tags, and conversations. It provides one managed interface for connecting business communications to AI workflows.
- [ActivitySmith MCP](https://composio.dev/toolkits/activitysmith_mcp) - ActivitySmith MCP is a hosted service for sending push notifications and iOS Live Activities to your devices. It provides an official MCP server for reliable, agent-ready device updates.
- [Agent mail](https://composio.dev/toolkits/agent_mail) - Agent mail provides AI agents with dedicated email inboxes for sending, receiving, and managing emails. It empowers agents to communicate autonomously with people, services, and other agents—no human intervention needed.
- [AgentMail MCP](https://composio.dev/toolkits/agent_mail_mcp) - AgentMail MCP is a hosted email and calendar service for AI agents. It gives agents managed access to inboxes, threads, drafts, files, and events.
- [AgentPhone](https://composio.dev/toolkits/agentphone) - AgentPhone is a communications platform for AI-powered phone numbers, voice calls, messaging, and WhatsApp. It helps you manage agent conversations, contacts, webhooks, and usage from one place.
- [Aircall](https://composio.dev/toolkits/aircall) - Aircall is a cloud-based phone and call-center platform for business communications. It centralizes calls, contacts, teams, numbers, and tags in one place.
- [Android Texter](https://composio.dev/toolkits/android_texter) - Android Texter is an API service that connects Android phones to SMS, MMS, contacts, and device data. Use it to automate mobile messaging without building your own phone-to-API bridge.
- [Basecamp](https://composio.dev/toolkits/basecamp) - Basecamp is a project management and team collaboration tool by 37signals. It helps teams organize tasks, share files, and communicate efficiently in one place.
- [Blooio](https://composio.dev/toolkits/blooio) - Blooio is a stable v2 API platform for messaging, chats, contacts, groups, phone numbers, and account analytics. It gives teams a clean way to build reliable communication workflows without stitching together fragile custom APIs.
- [Callback24](https://composio.dev/toolkits/callback24) - Callback24 is a telephony API for managing phone calls, users, services, and routing groups. It centralizes call control and routing to automate voice workflows and operations.
- [CallOnTheGo](https://composio.dev/toolkits/callonthego) - CallOnTheGo is a telephony API for managing phone numbers, caller IDs, suppression lists, audio assets, contact lists, and Voice AI campaigns. It provides programmatic control over calling infrastructure and campaign automation for scalable voice outreach.
- [Carbon Voice MCP](https://composio.dev/toolkits/carbon_voice_mcp) - Carbon Voice MCP is a voice-first collaboration platform for messages, conversations, and workflows. Use it to centralize voice communications and streamline team collaboration.
- [CardClan](https://composio.dev/toolkits/cardclan) - CardClan is a digital card platform for creating and sending personalized team cards. Use it to celebrate moments, share card links, and manage card workflows without extra coordination.
- [Chatwork](https://composio.dev/toolkits/chatwork) - Chatwork is a team communication platform with group chats, file sharing, and task management. It helps businesses boost collaboration and streamline productivity.

## Frequently Asked Questions

### How is Composio different from Google's official Gmail MCP server?

Google's official Gmail MCP server is a hosted Gmail-only server with 30 tools on /mcp/v1 and 25 on /mcp/v1self, OAuth 2.0 setup in Google Cloud, Workspace admin controls, and approval gates for sensitive actions. Composio exposes 61 Gmail tools, 2 triggers, Composio-managed OAuth, service-to-service OAuth, Proxy Execute for unmapped Gmail API endpoints, and access to Gmail alongside 2,000+ other apps through one MCP endpoint.

### Should I use Gmail MCP or the Gmail REST API?

Use Google's Gmail MCP server when an agent needs direct, hosted Gmail actions with Google's built-in approval flow. Use the REST API when you are building a deterministic backend, data pipeline, or admin-controlled integration. Composio gives agents MCP tools, gives developers API-style control, and lets Proxy Execute call any Gmail API endpoint with the connected account's credentials.

### Why can Gmail MCP OAuth setup fail even when my OAuth client exists?

Google's official server requires the OAuth client, Gmail API, and Gmail MCP API to be in the same Google Cloud project, and user-delegated OAuth clients must be marked Use this client for an AI-powered agent. Some clients also need offline access for refresh tokens, and sensitive or restricted Gmail scopes can trigger OAuth verification or a security assessment if data is stored or transmitted on servers.

### How does Composio keep my Gmail credentials and data secure?

Composio is SOC 2 Type II attested and ISO/IEC 27001:2022 certified, with reports and DPAs available in the Trust Center. Credentials are stored in an AES-256 encrypted vault and injected server-side, so raw tokens never enter the LLM context. Zero Data Retention and Composio Firewall are available as Pro add-ons and included on Enterprise, and BYOC on Enterprise can run Composio in your own cloud account.

### Can I prevent an AI agent from running destructive Gmail actions?

Yes. Create a session with tags={"disable": ["createHint", "updateHint", "destructiveHint"]} to keep it read-only, use per-tool allowlists for the exact Gmail tools the task needs, and route sensitive actions through human approval. Tag filters do not cover Proxy Execute, so turn it off for read-only agents.

### Can I use Gmail alongside other apps through one MCP endpoint?

Yes. Composio connects Gmail with 2,000+ apps such as Slack, Salesforce, Google Sheets, Jira, Zendesk, Stripe, and Google Drive behind one hosted MCP endpoint, and it finds the tools each task needs at run time.

### Is Composio Gmail MCP free to start?

Yes. The Hobby plan is free with no credit card required and includes 100,000 tool calls a month, up to 20,000 on Composio-managed apps, 50,000 trigger events a month, up to 10,000 on managed apps, 3 team members, and $2 in Instant Tool credits. Pro starts at $29 a month, returned as $29 in usage credit, with unlimited team members and spend caps.

---
[See all toolkits](https://composio.dev/toolkits) · [Composio docs](https://docs.composio.dev/llms.txt)

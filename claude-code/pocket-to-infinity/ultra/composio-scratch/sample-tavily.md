# Tavily

```json
{
  "name": "Tavily",
  "slug": "tavily",
  "url": "https://composio.dev/toolkits/tavily",
  "markdown_url": "https://composio.dev/toolkits/tavily.md",
  "logo_url": "https://logos.composio.dev/api/tavily",
  "categories": [
    "data & analytics"
  ],
  "is_composio_managed": false,
  "updated_at": "2026-11-26T17:35:25.066Z"
}
```

![Tavily logo](https://logos.composio.dev/api/tavily)

## Description

Securely connect your AI agents and chatbots (Claude, ChatGPT, Cursor, etc) with Tavily MCP or direct API to search documents, filter results, extract key insights, and retrieve structured data through natural language.

## Summary

Tavily offers powerful search and data retrieval from documents, databases, and the web. It helps teams locate and filter information instantly, saving hours on research.

## Categories

- data & analytics

## Toolkit Details

- Tools: 5

## Images

- Logo: https://logos.composio.dev/api/tavily

## Authentication

- **Api Key**
  - Type: `api_key`
  - Description: Api Key authentication for Tavily.
  - Setup:
    - Configure Api Key credentials for Tavily.
    - Use the credentials when creating an auth config in Composio.

## Suggested Prompts

- Find latest news about electric vehicles
- Search for recent AI research papers
- Get top articles on remote work trends
- Locate product reviews for noise-cancelling headphones

## Supported Tools

| Tool slug | Name | Description |
|---|---|---|
| `TAVILY_CRAWL` | Tavily crawl | Tool to perform intelligent graph-based website crawling with parallel path exploration and content extraction. Use when you need to traverse and extract content from multiple pages of a website following specific patterns or instructions. Supports depth/breadth controls, domain filtering, and natural language instructions for guided crawling. |
| `TAVILY_EXTRACT` | Tavily extract | Extract web page content from specified URLs using Tavily, with optional image extraction and query-based content reranking. Managed Tavily requests support basic extraction depth only. |
| `TAVILY_GET_USAGE` | Get Tavily usage | Tool to retrieve API key and account usage statistics from Tavily. Use when you need to check credit consumption, limits, and per-endpoint usage for search, extract, crawl, map, and research operations. |
| `TAVILY_MAP` | Tavily map website | Tool to map a website and discover its pages. Use when you need to scan a website and get a structured list of URLs/pages it contains without extracting full content. |
| `TAVILY_SEARCH` | Tavily search | Search the web via Tavily with controls for search depth, result count, and domain filtering. Results can include images, an answer, and raw page content. Managed requests support basic depth only. |

## Supported Triggers

None listed.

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

Initialize Composio with the OpenAI Responses provider and create a session scoped to Tavily
```python
import json
from openai import OpenAI
from composio import Composio
from composio_openai import OpenAIResponsesProvider

composio = Composio(provider=OpenAIResponsesProvider())
client = OpenAI()

session = composio.create(user_id="your-user-id", toolkits=["tavily"])
tools = session.tools()
```

```typescript
import OpenAI from "openai";
import { Composio } from "@composio/core";
import { OpenAIResponsesProvider } from "@composio/openai";

const composio = new Composio({ provider: new OpenAIResponsesProvider() });
const client = new OpenAI();

const session = await composio.create("your-user-id", { toolkits: ["tavily"] });
const tools = await session.tools();
```

#### Path 1, Step 3: Run Tavily tools with your agent

Send a request, execute the Tavily tool calls through the session, and print the final answer
```python
response = client.responses.create(
    model="gpt-5.6-sol",
    tools=tools,
    input=[{"role": "user", "content": "Search recent news about electric vehicles in Europe"}],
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
  input: [{ role: "user", content: "Search recent news about electric vehicles in Europe" }],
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

Create a session scoped to Tavily and read its MCP URL and headers
```python
from composio import Composio

composio = Composio()
session = composio.create(user_id="your-user-id", toolkits=["tavily"], mcp=True)
```

```typescript
import { Composio } from "@composio/core";

const composio = new Composio();
const { mcp } = await composio.create("your-user-id", {
  toolkits: ["tavily"],
  mcp: true,
});
```

#### Path 2, Step 3: Connect your agent to the MCP server

Pass the session's MCP URL and headers to your agent and run a Tavily request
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
    system_prompt="You are a helpful assistant with access to Tavily tools.",
    tools=[],
    allowed_tools=["mcp__composio__*"],
)

async def main():
    async with ClaudeSDKClient(options=options) as client:
        await client.query("Search recent news about electric vehicles in Europe")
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
  prompt: "Search recent news about electric vehicles in Europe",
  stopWhen: stepCountIs(10),
});

console.log(text);
await client.close();
```

## What you can do with Tavily and AI agents

### Get a quick answer with sources

For chat apps (Claude, ChatGPT). Searches the web for your question and gives you a short answer with the links it came from.

Cost on Composio Instant: Less than $0.01

```text
Search the web for: [your question, e.g. what are the current EU rules for selling cosmetics online]. Give me a short answer and list the 5 sources you used, with links.
```

### Fix an error using current web answers

For code editors (Cursor, VS Code). Searches the web for your error message, reads the best matching pages and applies the fix that fits your code.

Cost on Composio Instant: About $0.02

```text
I'm getting this error in the file I have open: [paste error message]. Search the web for the cause, read the 2 most relevant results in full, and fix the code in this project. Tell me which source the fix came from.
```

### Get a morning brief on the topics you follow

For always-on agents (OpenClaw, Hermes). Searches the web each morning for your topics and messages you only the stories it hasn't sent before.

Cost on Composio Instant: About $0.02 per run

```text
Every morning at 8, search the web for today's news on [topic 1], [topic 2] and [topic 3]. Message me up to 5 stories you haven't sent me before, each with a one-line summary and the link. If nothing new came up, just say so.
```

## Why Use Composio?

### 1. AI Native Tavily Integration

- Supports both Tavily MCP and direct API based integrations
- Structured, LLM-friendly schemas for reliable tool execution
- Rich coverage for searching, filtering, and retrieving your Tavily data

### 2. Managed Auth

- Built-in API key management with secure storage and rotation
- Central place to manage, scope, and revoke Tavily access
- Per user and per environment credentials instead of hard-coded keys

### 3. Agent Optimized Design

- Tools are tuned using real error and success rates to improve reliability over time
- Comprehensive execution logs so you always know what ran, when, and on whose behalf

### 4. Enterprise Grade Security

- Fine-grained RBAC so you control which agents and users can access Tavily
- Scoped, least privilege access to Tavily resources
- Full audit trail of agent actions to support review and compliance

## Use Tavily with any AI Agent Framework

Choose a framework you want to connect Tavily with:

- [Claude Code](https://composio.dev/toolkits/tavily/framework/claude-code)
- [Cursor](https://composio.dev/toolkits/tavily/framework/cursor)
- [ChatGPT](https://composio.dev/toolkits/tavily/framework/chatgpt)
- [Claude Cowork](https://composio.dev/toolkits/tavily/framework/claude-cowork)
- [Antigravity](https://composio.dev/toolkits/tavily/framework/antigravity)
- [OpenAI Agents SDK](https://composio.dev/toolkits/tavily/framework/open-ai-agents-sdk)
- [Claude Agent SDK](https://composio.dev/toolkits/tavily/framework/claude-agents-sdk)
- [Grok Bot](https://composio.dev/toolkits/tavily/framework/grok-bot)
- [Muse](https://composio.dev/toolkits/tavily/framework/muse)
- [Codex](https://composio.dev/toolkits/tavily/framework/codex)
- [Kimi Code](https://composio.dev/toolkits/tavily/framework/kimi)
- [Grok Build](https://composio.dev/toolkits/tavily/framework/grok-build)
- [VS Code](https://composio.dev/toolkits/tavily/framework/vscode)
- [OpenCode](https://composio.dev/toolkits/tavily/framework/opencode)
- [OpenClaw](https://composio.dev/toolkits/tavily/framework/openclaw)
- [Hermes](https://composio.dev/toolkits/tavily/framework/hermes-agent)
- [Pi](https://composio.dev/toolkits/tavily/framework/pi-agent)
- [DeepSeek Harness](https://composio.dev/toolkits/tavily/framework/deepseek)
- [CLI](https://composio.dev/toolkits/tavily/framework/cli)
- [Google ADK](https://composio.dev/toolkits/tavily/framework/google-adk)
- [LangChain](https://composio.dev/toolkits/tavily/framework/langchain)
- [Vercel AI SDK](https://composio.dev/toolkits/tavily/framework/ai-sdk)
- [Mastra AI](https://composio.dev/toolkits/tavily/framework/mastra-ai)
- [CrewAI](https://composio.dev/toolkits/tavily/framework/crew-ai)

## Related Toolkits

- [Firecrawl](https://composio.dev/toolkits/firecrawl) - Firecrawl is a data connector that gives AI agents the live web and Firecrawl Alexandria through one API.
- [Exa](https://composio.dev/toolkits/exa) - Exa is a data extraction and search platform for gathering and analyzing information from websites, APIs, or databases. It helps teams quickly surface insights and automate data-driven workflows.
- [Serpapi](https://composio.dev/toolkits/serpapi) - SerpApi is a real-time API for structured search engine results. It lets you automate SERP data collection, parsing, and analysis for SEO and research.
- [Excel](https://composio.dev/toolkits/excel) - Microsoft Excel is the spreadsheet app in Microsoft 365 for organizing, calculating and charting data. Finance, ops and sales teams use it to build models, track work and turn raw numbers into reports they can share.
- [Peopledatalabs](https://composio.dev/toolkits/peopledatalabs) - Peopledatalabs delivers B2B data enrichment and identity resolution APIs. Supercharge your apps with accurate, up-to-date business and contact data.
- [Snowflake](https://composio.dev/toolkits/snowflake) - Snowflake is a cloud data warehouse built for elastic scaling, secure data sharing, and fast SQL analytics across major clouds.
- [Posthog](https://composio.dev/toolkits/posthog) - PostHog is an open-source analytics platform for tracking user interactions and product metrics. It helps teams refine features, analyze funnels, and reduce churn with actionable insights.
- [21risk](https://composio.dev/toolkits/_21risk) - 21RISK is a web app built for easy checklist, audit, and compliance management. It streamlines risk processes so teams can focus on what matters.
- [0xArchive](https://composio.dev/toolkits/0xarchive) - 0xArchive is a crypto data service for historical and current market data, quality signals, feedback, and webhooks. It helps teams access reliable crypto data and manage REST integrations from one API.
- [0xArchive MCP](https://composio.dev/toolkits/0xarchive_mcp) - 0xArchive MCP is a crypto market data service for Hyperliquid, HIP-3, HIP-4, spot, and Lighter markets. It combines historical and live data with quality checks and webhook management.
- [21RISK MCP](https://composio.dev/toolkits/_21risk_mcp) - 21RISK MCP is a hosted MCP server for 21RISK checklists, audits, risks, and actions. It provides a simple, secure way to access 21RISK tools and documentation.
- [A7s MCP](https://composio.dev/toolkits/a7s_mcp) - A7s MCP is a hosted server for web traffic, AI reader, revenue, Search Console, and Cloudflare data. It brings SEO and AI visibility workflows into one agent-ready interface.
- [Abstract](https://composio.dev/toolkits/abstract) - Abstract provides a suite of APIs for automating data validation and enrichment tasks. It helps developers streamline workflows and ensure data quality with minimal effort.
- [AccuWeather](https://composio.dev/toolkits/accu_weather) - AccuWeather is a global weather service providing current conditions, forecasts, MinuteCast precipitation, alerts, and lightning data. Use it for fast, localized forecasts and real-time weather alerts.
- [Adafruit IO](https://composio.dev/toolkits/adafruit_io) - Adafruit IO is Adafruit's cloud platform for connected device and IoT project data. It helps you store, visualize, and act on sensor feeds without running your own backend.
- [Addressfinder](https://composio.dev/toolkits/addressfinder) - Addressfinder is a data quality platform for verifying addresses, emails, and phone numbers. It helps you ensure accurate customer and contact data every time.
- [Aevia Modeler MCP](https://composio.dev/toolkits/aeviamodeler_mcp) - Aevia Modeler MCP is a hosted sustainability modeling service for life cycle assessment data and research. It helps teams build product systems and evaluate environmental impacts with structured tools.
- [Agentql](https://composio.dev/toolkits/agentql) - Agentql is a toolkit that connects AI agents to the web using a specialized query language. It enables structured web interaction and data extraction for smarter automations.
- [Agenty](https://composio.dev/toolkits/agenty) - Agenty is a web scraping and automation platform for extracting data and automating browser tasks—no coding needed. It streamlines data collection, monitoring, and repetitive online actions.
- [Agenty MCP](https://composio.dev/toolkits/agenty_mcp) - Agenty is a web scraping and automation platform for extracting data from websites. Its MCP server gives AI agents direct access to scraping, crawling, and data automation tools.

## Frequently Asked Questions

### Do I need my own developer credentials to use Tavily with Composio?

Yes, Tavily requires you to configure your own API key credentials. Once set up, Composio handles secure credential storage and API request handling for you.

### Can I use multiple toolkits together?

Yes! Composio's Tool Router enables agents to use multiple toolkits. [Learn more](https://docs.composio.dev/tool-router/overview).

### Is Composio secure?

Composio is SOC 2 and ISO 27001 compliant with all data encrypted in transit and at rest. [Learn more](https://trust.composio.dev).

### What if the API changes?

Composio maintains and updates all toolkit integrations automatically, so your agents always work with the latest API versions.

---
[See all toolkits](https://composio.dev/toolkits) · [Composio docs](https://docs.composio.dev/llms.txt)

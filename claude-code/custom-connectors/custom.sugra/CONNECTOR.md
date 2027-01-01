# Sugra

- `custom.sugra` connects Muse to the Sugra API, primary-source markets, macro, news, earth, entity and research data. It authenticates with the registered `api_key` credential in the `x-api-key` header and calls only `sugra.ai` and `mcp.sugra.ai`.

- The helper is `~/workspace/custom-connectors/custom.sugra/bin/sugra.py`. It runs authenticated reads against `https://sugra.ai` and one unauthenticated health check.

- Free tier allows 50 requests per day. Spend calls deliberately and batch questions into few endpoints.

## Connect

- The connection was registered with `credentials.request_api_access` and these details. Reuse them to reconnect:

```json
{
  "provider": "sugra",
  "auth_scheme": "api_key",
  "placement": "custom_header:x-api-key",
  "api_hosts": ["sugra.ai", "mcp.sugra.ai"]
}
```

- Prove access with one harmless authenticated read:

```text
python3 ~/workspace/custom-connectors/custom.sugra/bin/sugra.py get "/api/v1/fred/series/GDP?limit=3"
```

## Credentials

- The registered connection holds the credential. Helpers import `/opt/muse/skills/custom-connector-setup/bin/dynamic_credentials.py`, which returns an `hsurr:` surrogate and places it where the provider reads the key. Muse swaps in the real credential only on an approved request to a registered host.

- Never put a key, token, password or cookie in this doc, a helper, a command argument, an environment variable or a log. Never ask the user to paste one in chat.

- Keep redirects disabled on authenticated requests.

- On a 401 or 403, check the request first. Confirm that the helper attached the credential, that the host is registered and that the placement and scopes match.

- Only when a request that carried the credential is still rejected, call `credentials.request_api_access` with the details above and `"reconnect": true`.

## Read data

- Run any documented Sugra GET endpoint by path. This reads data and changes nothing.

```text
python3 ~/workspace/custom-connectors/custom.sugra/bin/sugra.py get "/api/v1/fred/series/GDP?limit=3"
```

- Verified 2026-12-29. The response carries `data` with series metadata and observations, and `meta` with endpoint, source, citation and data age. Cite the source from `meta.citation` when reporting values.

- System endpoints `/health`, `/about`, `/services` and `/sources` need no key. The helper health command timed out once through the proxy on 2026-12-29 while the authenticated read succeeded, so treat a health timeout as network noise, not a credential failure.

```text
python3 ~/workspace/custom-connectors/custom.sugra/bin/sugra.py health
```

- Endpoint discovery beyond the verified FRED path is untested through this helper. The hosted MCP server at `https://mcp.sugra.ai/mcp` is the alternate route and is untested through this connector.

## Pocket to Infinity

- All 149 Sugra-gateway tools in Pocket flipped from blocked on connect to invocable on 2026-12-29. Their registry entrypoint names this helper.

- Route a Pocket tool by finding it, then calling the matching Sugra endpoint path with the helper:

```text
python3 ~/workspace/pocket-to-infinity/pocket.py search sugra
python3 ~/workspace/pocket-to-infinity/pocket.py invoke <idx>
```

## Recover from errors

- A 401 or 403 means the credential was missing, misplaced or rejected. Check placement and host before reconnecting, and do not retry blindly because each attempt may spend quota.

- A timeout on the unauthenticated health endpoint means proxy or network noise. Verify with one authenticated read instead of repeating health checks.

- After a failed or timed-out change, check the current state with a read before trying again, because the first request may have completed. This connector performs reads only.

## Limits

- Free tier is 50 requests per day across the account. Every authenticated helper call counts.

- This connector reads data only. It places no trades and changes nothing at Sugra.

- Only the FRED series read is verified. Other endpoints follow the same path pattern but are untested.

## Related skills

- [Pocket to Infinity](~/workspace/custom-skills/pocket-to-infinity/SKILL.md)

- Use `muse.skill_search` to find other skills and `muse.connector_search` to find other connectors.

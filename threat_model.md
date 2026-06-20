# STRIDE Threat Model - Shopping Assistant Agent

This document presents a systematic STRIDE threat modeling assessment conducted on the `shopping-assistant` agent codebase and architecture.

## System Boundaries & Data Flows
- **User Interface**: The user interacts with the agent via prompts (e.g., in the playground or runtime API).
- **Core Agent**: The `shopping_assistant` agent parses instructions and determines whether to invoke tools.
- **Redemption Tool**: `redeem_discount_code(code, user_id)` validates codes against `DISCOUNT_CODES` (in-memory state) and validates users against `REGISTERED_USER_IDS`.
- **API Boundary**: Calls the Gemini API using an explicitly configured API key.
- **Execution Hook Boundary**: Hook `tool-validation` intercepts all `run_command` tool calls using `validate_tool_call.py`.

---

## STRIDE Evaluation

### 1. Spoofing
- **Analysis**: The `redeem_discount_code` tool validates the `user_id` argument against a hardcoded set of registered users (`REGISTERED_USER_IDS`).
- **Vulnerabilities**:
  - **No Authentication**: The agent relies solely on the user declaring their user ID in the chat prompt. Any caller can spoof a registered user ID (e.g., declaring *"I am user123"*) to redeem discounts.
- **Countermeasures**:
  - Integrate an identity provider (IdP) or require the runtime to pass a cryptographically signed user session token that the tool verifies, rather than relying on prompt-supplied user IDs.

### 2. Tampering
- **Analysis**: Code states and discount redemptions are stored in an in-memory dictionary `DISCOUNT_CODES`.
- **Vulnerabilities**:
  - **Ephemeral State**: Because the state is in-memory, restarting the server or running the agent in multi-instance serverless environments (like Cloud Run) will reset or desynchronize code redemption states.
  - **Parameter Manipulation**: Prompt injection could manipulate parameters passed by the LLM to the tool (e.g. bypassing the user verification by sending empty values or malformed parameters).
- **Countermeasures**:
  - Persist discount code states in a secure transactional database (e.g. Cloud SQL or Firestore) with ACID properties to ensure one-time redemption.
  - Add schema-level validation constraints on input parameters in `app/agent.py`.

### 3. Repudiation
- **Analysis**: The tool returns status strings directly to the agent runtime, and no external audit log is populated.
- **Vulnerabilities**:
  - **Lack of Persistent Audit Logs**: If a dispute arises, there is no permanent, tampering-resistant log record of which user ID claimed which code, when, and from what IP address.
- **Countermeasures**:
  - Write transaction logs to a secure, append-only centralized logging destination (e.g., Cloud Logging or BigQuery) with immutable retention policies.

### 4. Information Disclosure
- **Analysis**: The `Gemini` model is configured with a hardcoded mock key `api_key="AIzaSyD-mock-key-value-12345"`. Additionally, validation scripts output raw error messages on failure.
- **Vulnerabilities**:
  - **Credential Leakage**: The hardcoded API key prefix `AIzaSy` is visible in the source control repository (currently detected by Semgrep).
  - **Traceback Exposure**: Runtime validation failures output raw stack trace strings, which might disclose system paths or file structures.
- **Countermeasures**:
  - Move credentials out of code to environment variables (`GEMINI_API_KEY`) or secure secret vaults (GCP Secret Manager).
  - Sanitize all error responses returned by hooks to prevent leaking raw tracebacks to the agent.

### 5. Denial of Service (DoS)
- **Analysis**: The agent invokes external LLM endpoints and runs validation scripts locally.
- **Vulnerabilities**:
  - **Resource Exhaustion**: The model is set to retry up to 3 times. An attacker sending continuous requests or prompting the agent into recursive loops can exhaust API quota, causing system-wide denial of service.
- **Countermeasures**:
  - Implement rate-limiting at the API gateway or endpoint level (e.g. FastAPI middleware) restricting the number of requests per user.

### 6. Elevation of Privilege
- **Analysis**: The `validate_tool_call.py` script intercepts command execution hooks to block destructive commands.
- **Vulnerabilities**:
  - **Hook Bypass**: The validation script checks commands via basic regular expressions. Attackers could bypass these checks using shell obfuscation techniques (e.g. base64-encoding, concatenation, or environment variable interpolation) to run blocked commands.
- **Countermeasures**:
  - Avoid running arbitrary commands. Restrict the agent environment using a secure, jailed container sandbox (e.g., gVisor) with minimal shell permissions.

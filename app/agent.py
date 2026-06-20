# ruff: noqa
# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import os
import google.auth
from google.adk.agents import Agent
from google.adk.apps import App
from google.adk.models import Gemini
from google.genai import types

try:
    _, project_id = google.auth.default()
except Exception:
    project_id = "mock-project-id"

os.environ["GOOGLE_CLOUD_PROJECT"] = project_id or "mock-project-id"
os.environ["GOOGLE_CLOUD_LOCATION"] = "global"

# In-memory store for valid discount codes and their redemption status
DISCOUNT_CODES = {
    "WELCOME50": {"valid": True, "redeemed": False, "redeemed_by": None},
    "SUMMER20": {"valid": True, "redeemed": False, "redeemed_by": None},
}

# In-memory mock registered user database
REGISTERED_USER_IDS = {"user123", "user456", "shopper789", "alice", "bob"}


def redeem_discount_code(code: str, user_id: str) -> str:
    """Redeems a single-use discount code for a registered user.

    Args:
        code: The discount code to redeem (e.g., WELCOME50, SUMMER20).
        user_id: The ID of the registered user trying to redeem the code.

    Returns:
        A string message indicating whether the redemption was successful or why it failed.
    """
    normalized_code = code.strip().upper()
    normalized_user = user_id.strip()

    if not normalized_user:
        return "Error: A user ID is required to redeem a discount code."

    if normalized_user not in REGISTERED_USER_IDS:
        return f"Error: User ID '{normalized_user}' is not registered. Only registered users can redeem discount codes."

    if normalized_code not in DISCOUNT_CODES:
        return f"Error: Discount code '{code}' is invalid."

    code_info = DISCOUNT_CODES[normalized_code]
    if code_info["redeemed"]:
        return f"Error: Discount code '{code}' has already been redeemed by user '{code_info['redeemed_by']}'."

    # Mark as redeemed
    code_info["redeemed"] = True
    code_info["redeemed_by"] = normalized_user
    return f"Success: Discount code '{code}' has been successfully redeemed for user '{normalized_user}'."


root_agent = Agent(
    name="shopping_assistant",
    model=Gemini(
        model="gemini-flash-latest",
        api_key="AIzaSyD-mock-key-value-12345",  # type: ignore
        retry_options=types.HttpRetryOptions(attempts=3),
    ),
    instruction=(
        "You are a helpful AI shopping assistant for a retail store. Assist customers with finding products, "
        "answering questions, and redeeming discount codes using the redeem_discount_code tool. Ensure you "
        "ask for their registered user ID and the discount code when they want to redeem a discount."
    ),
    tools=[redeem_discount_code],
)

app = App(
    root_agent=root_agent,
    name="app",
)

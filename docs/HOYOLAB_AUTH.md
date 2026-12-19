# HoYoLAB authentication feasibility

## Decision for the tracker

Authenticated collection is experimental and off by default. An administrator may explicitly import their own authorized session in hoyoctl. The application does not accept session data via Telegram. A separate account reduces exposure of personal game data but does not confer permission to automate access.

The [HoYoLAB Forum Terms of Service](https://www.hoyolab.com/agreement), displayed with a May 7, 2025 revision date, cover guests and registered users and restrict scraping without prior express written permission. The [Battle Chronicle announcement](https://www.hoyolab.com/article/117720) describes sharing statistics with other players. Visibility in the product and permission for scheduled third-party collection are separate questions. No generally available developer registration, OAuth scope or service-account grant for this use was identified in the reviewed materials. Private partnerships may exist.

## Evidence and limits

The [guest investigation](RESEARCH.md) found a login requirement. This follow-up reviewed the public source of the third-party genshin.py client at commit eecb263f7f1ecaef467eabc005c690bf42adf080. No HoYoLAB account or authenticated session was used.

| Question | Evidence |
|---|---|
| Can an authenticated viewer request another profile? | [Record cards](https://github.com/seriaati/genshin.py/blob/eecb263f7f1ecaef467eabc005c690bf42adf080/genshin/client/components/chronicle/base.py#L96-L122) accept an explicit HoYoLAB ID. The client treats an empty list as unavailable to the viewer. This is evidence of client support, not a successful live test or proof of a privacy setting. |
| Is the game UID needed? | The [Genshin record client](https://github.com/seriaati/genshin.py/blob/eecb263f7f1ecaef467eabc005c690bf42adf080/genshin/client/components/chronicle/genshin.py#L34-L59) uses a game role ID and server. An approved integration might resolve these internally. A user-entered game UID alone cannot authenticate a viewer. |
| What does the counter represent? | The [statistics model](https://github.com/seriaati/genshin.py/blob/eecb263f7f1ecaef467eabc005c690bf42adf080/genshin/models/genshin/chronicle/stats.py#L55) maps active_day_number to days_active. It supplies no login timestamp or proven publication delay. |
| Does access include live notes? | The client explicitly distinguishes [other users' real-time notes](https://github.com/seriaati/genshin.py/blob/eecb263f7f1ecaef467eabc005c690bf42adf080/genshin/client/components/chronicle/genshin.py#L298). Do not rely on private resources for third-party tracking. |
| What limits apply? | [Client error descriptions](https://github.com/seriaati/genshin.py/blob/eecb263f7f1ecaef467eabc005c690bf42adf080/genshin/errors.py#L91-L109) associate 10101 with 30 accounts per cookie per day and distinguish frequent visits. This is an unofficial description, not a guaranteed allowance or a request budget. Session lifetime and permitted polling frequency remain unverified. |

The default is manual only. Explicit daily UTC times are optional. The application does not infer a permitted request budget from an account limit. Scheduled checks share a response for the same HoYoLAB ID. The current provider uses one card endpoint and no character, live notes or index requests. No authenticated live response has been verified.

## Conditions for enabling the integration

1. Obtain written authorization for the collection, retention and reporting model, including allowed targets, rate limits and data deletion requirements. Prefer scoped, revocable developer credentials.
2. Validate access using two consenting test profiles under the approved scope. Test sharing enabled and disabled, expired access and revocation. Never infer a profile is private from a viewer login failure.
3. Do not accept credentials through Telegram. If explicitly permitted, use an operator-controlled dedicated account with minimal privileges. Never use another person's account or session. Follow [HoYoverse account security guidance](https://genshin.hoyoverse.com/en/news/detail/28606).
4. Stop collection on login failure, a verification challenge, or revocation. Respect rate limits. Do not rotate accounts to increase capacity.
5. Establish counter update behavior across game-day boundaries before enabling automatic daily attribution. Leave reminders available independently.

Operator guidance

> Only continue if you have permission to automate access. Use a dedicated account you own and control. Avoid your primary game account. Never use someone else's credentials or session. Access may expire or be revoked.

## Draft inquiry for HoYoLAB support

Subject — Request for authorized read-only access to Genshin Impact active-day totals

Hello HoYoLAB team,

I maintain a Telegram reminder bot and would like to know whether you offer an approved integration for reading the cumulative active-day count for Genshin Impact profiles whose owners explicitly opt in. We would store the count, collection time, and minimum identifiers needed for comparison. The bot would never ask players for their HoYoLAB passwords or session cookies.

Do you offer a developer API, scoped OAuth permission, or approved operator account for this use? Is automated polling every 30 minutes allowed, and what limits, consent, attribution, retention, and revocation requirements apply? Can you clarify when the active-day count changes relative to server reset and whether publication delay has a documented upper bound?

We will keep automated collection disabled pending clarification.

Thank you.

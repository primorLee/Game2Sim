# Source correspondence: Supermarket Simulator, one adapted early business day
Sources:
- Nokta Games official Steam page, About This Game: https://store.steampowered.com/app/2670630/Supermarket_Simulator/ . Developer describes arranging merchandise, ordering/unpacking, stocking shelves, scanning purchases, cash/card payments, customer satisfaction and revenue/profit.
- Public recorded first-game guide https://www.youtube.com/watch?v=jPNVI4kB1AQ, published chapters opening the store at 21:16 (https://www.youtube.com/watch?v=jPNVI4kB1AQ&t=1276s) and closing at 9PM 29:16 (https://www.youtube.com/watch?v=jPNVI4kB1AQ&t=1756s). Public video chapter metadata verified; video content inaccessible to current web tool, no claim its images were newly viewed or the original commercial game played. 
- Original opening/closing mechanics corroborated by ordinary-game player discussion https://steamcommunity.com/app/2670630/discussions/0/591784958348198886/ . Scope is early small-shop business day, not advanced later expansions, shoplifting/security, deliveries, or multiplayer.
 
Current selected simulation models a source-inspired whole business-day start-to-end rather than earlier checkout-only subepisode: closed 08:00, real opening sign contact, physical customer arrivals and departures, six actual supported stocking events, actual held scans and matching packed support before receipt, physical card confirmation, actual trading clock to21:00, physical close and ledger. Two authored customer bodies each 65 kg, actual force-driven movement and collisions. The day lasts 650 physical simulation seconds after opening; actual source game time is compressed rather than literal match. Adapted prices $3.99/$5.49, starter cost $5.70 and fixed overhead $0.50 are transparent authored values; actual receipts/net computed from physical transactions, not hardcoded outcome. Player performs both stocking and cashier work; shoppers' individual cart/product gathering represented by robot selected-stock fetch, as disclosed. Card-only configuration, not arbitrary score by action name.
 
## Kept, changed, left out

| Player-facing element of one early store day | Our task | Class |
|---|---|---|
| Start with shop closed before business opens | Initial closed state and public 08:00; no customers served before opening | Kept |
| Order/receive initial goods | Received cartons already available; starter expense counted, ordering UI omitted | Changed |
| Handle physical merchandise | Actual individual free cartons and force/contact transport | Kept |
| Unpack delivery cartons | Initial stock is already unpacked | Missing |
| Separate grocery products | Six authored identifiable SKUs | Kept |
| Set prices | Fixed scenario prices, player price-setting not implemented | Missing |
| Restock designated shelf product location | Actual matching supported placement | Kept |
| Open store by sign | Native real finger/contact/slide opening, same player-level operation | Kept |
| Open-to-21:00 day clock | Actual normalized day-clock after opening, 650 physical seconds | Changed |
| Customers arrive and queue | Two native weighted force-actuated characters arrive/exit rather than full crowd | Changed |
| Customer selects available shelf goods | Robot fetches requested stocked item | Changed |
| Scan merchandise | True native held item physically passes reader | Kept |
| Cash or card payment | Physical card terminal confirmation; cash omitted | Changed |
| Receipt/revenue accounting | Genuine accepted paid receipts and actual integer-cent gross | Kept |
| Wait/customer satisfaction | Authored urgent customer patience155s after opening, departure forfeits receipt | Changed |
| Restock during day | Physical shelf replenishment while open | Kept |
| Close business at 21:00 | Physical close sign after end-of-day customer exit; no new customer intake, outstanding unpaid departure adapted | Changed |
| Daily statistical closeout | Actual gross, cost, overhead/net and served/departed/stock counters; simplified fixed economics | Changed |
| Navigable distinct shop storage and checkout areas | Actual shelves and connecting aisle/station/entrance | Kept |
 
9 kept +8 changed +2 missing = 13/19 weighted match, 68.42%. This is source-derived scoped correspondence, not a claim exact commercial game map or exact game economy. Complete-day implementation is now materially stronger: actual physical opening and closing and real daily ledger, not renamed endpoints. Latest independent full-day Stretch and LEAP exploratory wins were observed, but their exact new hard-stop source is presently undergoing native qualification, so do not copy older matrix outcomes or identify it as accepted. Full source footage still not independently watched; state source evidence limitation explicitly.
 
## Rules

Actual score grammar: six correct supported shelf placements plus both real held scans and actual paid receipts (10 subgoals), physically opening and closing store (2 further scored progress events). Non-grasp action kinds: drive, held optical scan, physical native press. Real customer arrival/exit are state constraints, not arbitrary points. 
## Scoring, start, and end

Correct-vs-bulk-first losing schedule changes only urgent patience rule in rule-off. Neither wrong nor shortcut is supposed to stop the day early; actual day closes with ledger even if missing one receipt. Full closing also checks both actual customer exits. No external real payment, no original game assets.

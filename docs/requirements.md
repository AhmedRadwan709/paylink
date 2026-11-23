# PayLink — Requirements Pack

## 1. Problem summary

(write your half-page summary here)

## 2. Stakeholders

| Stakeholder | Role | Main concerns | Related FRs |
|---|---|---|---|
| Customer (basic) | Person who registers and pays utility bills from a wallet through the mobile app | Paying quickly without queuing; seeing the exact amount, fee and total before paying; never being charged twice or charged for a payment the biller never received; receipts | FR-1, FR-3, FR-4, FR-7, FR-8, FR-9, FR-10, FR-12, FR-22, FR-27 |
| Verified customer | Customer upgraded to a higher verification level | Higher daily limit (30,000 instead of 5,000 EGP); same correctness guarantees | FR-2, FR-18 |
| Agent | Small shop with a PayLink terminal that pays bills for customers and accepts cash top-ups | Earning the 40% commission on the service fee; commission credited correctly when a payment completes | FR-4, FR-17 |
| Biller (ElectroCo, AquaCo, TopUpNet, NetCo) | Utility company that issues bills and receives payments | Being paid fast and correctly; correct references; settlement files matching PayLink's records | FR-8, FR-14, FR-15, FR-26 |
| Admin | PayLink employee who manages the catalogue and configuration | Adding, editing and disabling billers and services; changing fees and limits without redeploying; seeing daily totals | FR-6, FR-24, FR-28 |
| Support employee | PayLink employee who handles customer problems | Finding any payment by reference with its full history; blocking and unblocking accounts; reviewing reconciliation differences; approving refunds | FR-20, FR-21, FR-26, FR-27 |
| PayLink management | Owners of the business | Fee income and agent costs; customer trust; a system that is correct with money, easy to extend with new billers and ready for the busiest day of the month | FR-16, FR-28 |
| Regulator | Authority overseeing companies that hold customer money | Customer funds protected; every money movement traceable and auditable | FR-5, FR-25 |
| SMS / email / push notification provider | External services that deliver receipts and failure messages | Receiving messages to send; failures handled without affecting payments | FR-22, FR-23 |

Only stakeholders named in the brief are listed. The card payment provider and the development team were left out because the brief only implies them.

## 3. User stories

### 3.1 Accounts and Wallet
#### US-01: Register with basic verification
- **Linked FR:** FR-1 · **Priority:** Must

**Story:** As a customer, I want to register and receive a basic verification level so that I can start using my wallet within the basic limits.

**Acceptance criteria**
1. **Given** I am not registered, **when** I submit valid registration details, **then** my account and an empty wallet are created with verification level "Basic".
2. **Given** a mobile number is already registered, **when** I try to register with it, **then** the request is rejected with an "already registered" error and no account is created.
3. **Given** my account is Basic, **when** I make bill payments, **then** my daily payment limit is 5,000 EGP.

#### US-02: Upgrade to verified
- **Linked FR:** FR-2 · **Priority:** Should

**Story:** As a customer, I want to be upgraded to verified so that my daily payment limit is raised.

**Acceptance criteria**
1. **Given** my account is Basic, **when** I am upgraded to Verified, **then** my verification level changes to "Verified" and the change is recorded with a timestamp.
2. **Given** my account is Verified, **when** I make bill payments, **then** my daily limit is 30,000 EGP and each single payment must still be between 5 and 10,000 EGP.
3. **Given** my upgrade is not completed, **when** I make payments, **then** my account stays Basic and the 5,000 EGP daily limit still applies.

#### US-03: View wallet balance and transaction history
- **Linked FR:** FR-3 · **Priority:** Must

**Story:** As a customer, I want to view my available and held balances and my transaction history so that I know what I can spend and can track my money.

**Acceptance criteria**
1. **Given** I am logged in, **when** I open my wallet, **then** I see my available balance and my held balance as two separate amounts in EGP.
2. **Given** I have past transactions, **when** I open my history, **then** I see them newest first, each with date, type, amount, status and payment reference.
3. **Given** another customer's wallet, **when** I try to view its balance or history, **then** the request is refused and nothing is shown.

#### US-04: Top up the wallet
- **Linked FR:** FR-4 · **Priority:** Must

**Story:** As a customer, I want to top up my wallet by simulated card or agent cash so that I have funds to pay bills.

**Acceptance criteria**
1. **Given** I choose a simulated card top-up, **when** the simulated payment succeeds, **then** my available balance increases by exactly the top-up amount and the top-up appears in my history.
2. **Given** I choose agent cash, **when** the agent completes the cash top-up for me, **then** my available balance increases by the top-up amount and the top-up appears in my history.
3. **Given** the simulated card payment fails or the amount is zero or negative, **when** I attempt a top-up, **then** my balance is unchanged and I receive a clear error.

#### US-05: Ledger-based balances
- **Linked FR:** FR-5 · **Priority:** Must

**Story:** As PayLink management, I want every balance change recorded as a ledger entry, with balances computed from the ledger, so that every wallet balance is accurate and every money movement can be traced and proven.

**Acceptance criteria**
1. **Given** any balance change (top-up, hold, release, payment, refund), **when** it is processed, **then** a ledger entry is created with amount, type, reference and timestamp, and my balance equals the sum of my ledger entries.
2. **Given** a ledger entry cannot be written, **when** a balance change is attempted, **then** the change is not applied and my balance stays the same.
3. **Given** a transaction was posted wrongly, **when** it is corrected, **then** a new reversing entry is added and the original entry is never edited or deleted.

*All amounts use exact decimal types, never floating point.*

### 3.2 Biller Catalog
#### US-06: Add a biller and service
- **Linked FR:** FR-6
- **Priority:** Must

**Story:** As an **admin**, I want to **add a biller and its services to the catalog** so that **customers can pay new billers and services.**

**Acceptance criteria**
1. **Given** I am an admin, **when** I add a biller (e.g. ElectroCo) with a service (e.g. Electricity bills), its required input fields (e.g. meter number), its min and max amounts, and a status of active or disabled, **then** the biller and service are saved in the catalog with those values.
2. **Given** I am an admin, **when** I add a biller or service without its required catalog details, **then** nothing is saved and I see which details are missing.
3. **Given** I am not an admin, **when** I try to add a biller or service, **then** the request is refused and the catalog is unchanged.

#### US-07: Edit a biller and service
- **Linked FR:** FR-6
- **Priority:** Must

**Story:** As an **admin**, I want to **edit an existing biller or service** so that **its input fields and min and max amounts stay correct.**

**Acceptance criteria**
1. **Given** a biller and service exist in the catalog, **when** I change a catalog detail (e.g. the min and max amounts for TopUpNet's mobile top-up), **then** the change is saved and the catalog shows the new values.
2. **Given** I submit an edit with a required catalog detail removed or invalid, **when** I save, **then** the edit is rejected and the previous values stay unchanged.
3. **Given** I am not an admin, **when** I try to edit a biller or service, **then** the request is refused and the catalog is unchanged.

#### US-08: Disable a biller or service
- **Linked FR:** FR-6
- **Priority:** Must

**Story:** As an **admin**, I want to **disable a biller or service** so that **customers cannot use it when it should be unavailable.**

**Acceptance criteria**
1. **Given** a biller or service is active, **when** I disable it, **then** its status becomes "disabled" in the catalog.
2. **Given** a biller or service is disabled, **when** a customer tries to start a payment for it, **then** the request is rejected and no payment is created.
3. **Given** I am not an admin, **when** I try to disable a biller or service, **then** the request is refused and its status is unchanged.

#### US-09: See the list of billers
- **Linked FR:** FR-7
- **Priority:** Must

**Story:** As a **customer (basic or verified)**, I want to **see the list of billers and their services** so that **I can choose what I want to pay.**

**Acceptance criteria**
1. **Given** I am logged in, **when** I open the biller list, **then** I see the billers and services in the catalog (e.g. ElectroCo for electricity bills, AquaCo for water bills, TopUpNet for mobile top-up).
2. **Given** an admin has added a new biller or service, **when** I open the list, **then** I can see it.
3. **Given** a biller or service is disabled, **when** I open the list, **then** it is not shown as available to pay.

#### US-10: See the input fields a biller requires
- **Linked FR:** FR-7
- **Priority:** Must

**Story:** As a **customer (basic or verified)**, I want to **see the input fields each biller requires** so that **I know what details to enter before paying.**

**Acceptance criteria**
1. **Given** I select a biller and service, **when** the details open, **then** I see the required input fields defined in the catalog (e.g. meter number for ElectroCo, phone number for TopUpNet).
2. **Given** an admin has edited a biller's input fields, **when** I open that biller, **then** I see the updated fields.
3. **Given** I leave a required input field empty, **when** I try to continue, **then** I am told which field is missing and I cannot continue.
### 3.3 Payment Processing
#### US-11: Bill inquiry with amount, fee and total
- **Linked FR:** FR-8
- **Priority:** Must

**Story:** As a **customer (basic or verified)**, I want to **run a bill inquiry and see the amount, fee and total before paying** so that **I know exactly what I will be charged.**

**Acceptance criteria**
1. **Given** I enter my meter number for ElectroCo, **when** ElectroCo returns a bill of 350.00 EGP, **then** I see the amount 350.00 EGP, the fee 2.50 EGP and the total 352.50 EGP before I confirm.
2. **Given** I enter a mobile top-up amount of 50 EGP for TopUpNet, **when** the fee is calculated, **then** I see a fee of 1.00 EGP (1.5% is 0.75, the minimum is 1 EGP) and a total of 51.00 EGP.
3. **Given** a promotion period is active for the chosen biller, **when** I run an inquiry for that biller, **then** the fee shown is 0 EGP and the total equals the amount.
4. **Given** a biller is disabled, **when** I try to run an inquiry for it, **then** the inquiry is refused and no amount, fee or total is shown.

#### US-12: Pay a bill from the wallet
- **Linked FR:** FR-9
- **Priority:** Must

**Story:** As a **customer (basic or verified)**, I want to **pay a bill from my wallet** so that **I can pay quickly without queuing.**

**Acceptance criteria**
1. **Given** my available balance covers the total of 352.50 EGP and the fraud checks pass, **when** I confirm the ElectroCo payment, **then** the payment is sent to ElectroCo with a unique reference. When ElectroCo confirms, the payment becomes Completed, the hold becomes a final charge, and PayLink's fee income is credited.
2. **Given** my available balance is lower than the total, **when** I confirm the payment, **then** the payment becomes Rejected, no money is held and the biller is not called.

#### US-13: Repeated requests return the original result
- **Linked FR:** FR-10
- **Priority:** Must

**Story:** As a **customer (basic or verified)**, I want a **repeated request with the same idempotency key to return the original result** so that **I am never charged twice for one payment.**

**Acceptance criteria**
1. **Given** the mobile app sends the same payment twice because the network was slow, **when** the second request arrives with the same idempotency key, **then** there is one payment and one charge, and the second request returns the first result. **(Hard case #1)**
2. **Given** my original payment is already Completed, **when** a request with the same key arrives later, **then** it returns the Completed result and creates no new payment or hold.
3. **Given** my original payment ended Rejected, **when** a request with the same key arrives, **then** it returns the Rejected result and creates no new payment or hold.

#### US-14: Payment life cycle with allowed transitions only
- **Linked FR:** FR-11
- **Priority:** Must

**Story:** As **PayLink management**, I want **every payment to be in exactly one state and to follow only the transitions allowed by the life cycle** so that **the system stays correct with money and customer funds are never moved in an unexpected way.**

**Acceptance criteria**
1. **Given** a payment is Initiated, **when** the fraud checks pass and the wallet has enough funds, **then** it becomes FundsHeld. When a fraud check fails or funds are insufficient, then it becomes Rejected.
2. **Given** a payment is FundsHeld, **when** the request is sent to the biller, **then** it becomes SentToBiller. Given a payment is SentToBiller, when the biller confirms, then it becomes Completed. When the biller refuses, then it becomes Failed. When there is no answer within the timeout, then it becomes Unknown.
3. **Given** a payment is Unknown, **when** the biller later confirms (by callback, retry or settlement file), **then** it becomes Completed. When the biller later refuses, or reconciliation finds no payment, then it becomes Failed. Given a payment is Failed, when the hold is released to the wallet, then it becomes Refunded.
4. **Given** a payment is in any state, **when** a transition that is not in the life cycle is attempted (for example Unknown to Refunded directly, or any change out of Completed, Rejected or Refunded, which are final), **then** the transition is refused and the payment's state is unchanged.

#### US-15: Hold funds before calling the biller
- **Linked FR:** FR-12
- **Priority:** Must

**Story:** As a **customer (basic or verified)**, I want my **funds to be held before the biller is called** so that **the money for my payment is secured and cannot be spent twice.**

**Acceptance criteria**
1. **Given** my payment is Initiated and the fraud checks pass with enough funds, **when** the payment proceeds, **then** the total (e.g. 352.50 EGP) moves from my available balance to my held balance and the payment becomes FundsHeld before any request is sent to the biller.
2. **Given** my payment is FundsHeld, **when** the request is sent to the biller, **then** the payment becomes SentToBiller and the money stays held.
3. **Given** two payments from my wallet arrive at the same moment and the balance covers only one, **when** both are processed, **then** one succeeds, the other is Rejected, and my balance never goes negative. **(Hard case #4)**

#### US-16: Release held funds if the payment fails
- **Linked FR:** FR-12
- **Priority:** Must

**Story:** As a **customer (basic or verified)**, I want the **held funds to be released if my payment fails** so that **I am never charged for a payment the biller never received.**

**Acceptance criteria**
1. **Given** AquaCo refuses a payment with an error code, **when** the refusal is received, **then** the payment becomes Failed, the hold is released to my wallet, the payment becomes Refunded, and I get an SMS with a clear reason. **(Hard case #3)**
2. **Given** a payment is Failed, **when** the hold is released, **then** my available balance increases by the full held amount.
3. **Given** a payment is Unknown, **when** time passes with no confirmation or refusal, **then** the hold is not released automatically.

#### US-17: A timeout makes the payment Unknown
- **Linked FR:** FR-13
- **Priority:** Must

**Story:** As a **customer (basic or verified)**, I want a **payment that times out to become Unknown, with my money kept safe** so that **I am neither charged twice nor refunded while the biller may have received it.**

**Acceptance criteria**
1. **Given** ElectroCo takes 12 seconds to answer, **when** the 10-second timeout for live billers passes, **then** the payment becomes Unknown, I am told it is being processed, and my money stays held. **(Hard case #2)**
2. **Given** a payment is Unknown, **when** I view it, **then** it is not shown as Failed or Refunded.

#### US-18: Re-query Unknown payments by the retry rules
- **Linked FR:** FR-13
- **Priority:** Must

**Story:** As a **customer (basic or verified)**, I want an **Unknown payment to be re-queried by the retry rules** so that **it is resolved correctly without me paying again.**

**Acceptance criteria**
1. **Given** a payment is Unknown, **when** the retry rules run, **then** the biller is re-queried up to 3 times, after 1, 5 and 15 minutes.
2. **Given** a payment is Unknown, **when** a re-query shows the biller confirms the payment, **then** the payment becomes Completed.
3. **Given** a payment is Unknown, **when** a re-query shows the biller refuses the payment, **then** the payment becomes Failed.
4. **Given** a payment is Unknown and all 3 re-queries have been made, **when** the biller has still not confirmed or refused, **then** the payment stays Unknown, waits for reconciliation, and my money stays held (it is not refunded automatically).

#### US-19: Reject payments outside the single-payment limits
- **Linked FR:** FR-18
- **Priority:** Must

**Story:** As a **customer (basic or verified)**, I want a **payment outside the single-payment limits to be rejected with a clear reason** so that **I understand what to change.**

**Acceptance criteria**
1. **Given** I try to pay more than 10,000 EGP in one payment, **when** I submit it, **then** it is rejected with a reason stating that the maximum single payment is 10,000 EGP.
2. **Given** I try to pay less than 5 EGP in one payment, **when** I submit it, **then** it is rejected with a reason stating that the minimum single payment is 5 EGP.
3. **Given** a payment is rejected for its amount, **when** I check my wallet, **then** no money is held and the biller is not called.

#### US-20: Reject payments above the daily limit
- **Linked FR:** FR-18
- **Priority:** Must

**Story:** As a **customer (basic or verified)**, I want a **payment above my daily limit to be rejected with a clear reason** so that **I know my limit and how to raise it.**

**Acceptance criteria**
1. **Given** I am a basic customer and this payment would take my payments today above 5,000 EGP, **when** I submit it, **then** the payment becomes Rejected, no money is held, and the reason states the daily limit of 5,000 EGP.
2. **Given** I am a verified customer and this payment would take my payments today above 30,000 EGP, **when** I submit it, **then** the payment becomes Rejected, no money is held, and the reason states the daily limit of 30,000 EGP.
3. **Given** I was upgraded to verified, **when** I submit a payment that is above 5,000 EGP for the day but within 30,000 EGP, **then** the limit check does not reject it.
### 3.4 Biller Integration
#### US-21: Accept TopUpNet's asynchronous callbacks
- **Linked FR:** FR-14
- **Priority:** Must

**Story:** As the **biller TopUpNet**, I want PayLink to **accept my asynchronous callbacks with "success" or "failed"** so that **the final result of each mobile top-up is recorded correctly and I am paid correctly.**

**Acceptance criteria**
1. **Given** a customer submits a mobile top-up, **when** PayLink sends it to TopUpNet and TopUpNet replies "accepted", **then** the payment is not yet Completed and the customer's money stays held until the callback arrives.
2. **Given** TopUpNet replied "accepted", **when** TopUpNet calls PayLink's callback URL with "success", **then** the payment becomes Completed and the hold becomes a final charge.
3. **Given** TopUpNet replied "accepted", **when** TopUpNet calls the callback URL with "failed", **then** the payment becomes Failed, the hold is released to the customer's wallet, and the payment becomes Refunded.

#### US-22: Ignore duplicate callbacks
- **Linked FR:** FR-14
- **Priority:** Must

**Story:** As a **customer (basic or verified)**, I want **duplicate callbacks from TopUpNet to be ignored** so that **I am never charged twice for one top-up.**

**Acceptance criteria**
1. **Given** TopUpNet calls the callback twice with "success" for the same payment, **when** the second callback arrives, **then** the payment completes once and the second callback is ignored and logged. **(Hard case #6)**
2. **Given** a payment is already Completed, **when** a duplicate callback arrives, **then** my balance and ledger are unchanged, with no second charge and no second fee or commission credit.
3. **Given** a payment is already Failed, **when** a duplicate "failed" callback arrives, **then** the payment state is unchanged, the hold is not released a second time, and the duplicate is ignored and logged.

#### US-23: Pay electricity bills through ElectroCo
- **Linked FR:** FR-15
- **Priority:** Must

**Story:** As a **customer (basic or verified)**, I want to **pay electricity bills through ElectroCo** so that **I can pay my bill quickly from my wallet.**

**Acceptance criteria**
1. **Given** I enter my meter number, **when** PayLink sends the inquiry to ElectroCo (REST, JSON), **then** ElectroCo answers in under 1 second and I see the bill.
2. **Given** I confirm a payment, **when** ElectroCo confirms immediately, **then** the payment becomes Completed.
3. **Given** a payment was sent to ElectroCo, **when** ElectroCo gives no answer within the 10-second timeout, **then** the payment becomes Unknown and my money stays held. **(Hard case #2)**

#### US-24: Pay water bills through AquaCo
- **Linked FR:** FR-15
- **Priority:** Must

**Story:** As a **customer (basic or verified)**, I want to **pay water bills through AquaCo** so that **I can pay them from my wallet the same way as any other bill, whatever format AquaCo uses.**

**Acceptance criteria**
1. **Given** I pay a water bill, **when** PayLink sends the request to AquaCo (SOAP-style XML over HTTP) and AquaCo answers in 2 to 4 seconds, **then** the payment becomes Completed or Failed according to AquaCo's answer, and not Unknown.
2. **Given** AquaCo answers with its own field names and error codes, **when** PayLink processes the answer, **then** I see the same result and message format as for any other biller.
3. **Given** I try to pay more than the bill amount, **when** AquaCo rejects the payment, **then** the payment becomes Failed and the hold is released to my wallet.

#### US-25: One adapter per biller
- **Linked FR:** FR-15
- **Priority:** Must

**Story:** As **PayLink management**, I want **one adapter per biller that hides the biller's protocol and handles timeout, retry and callbacks** so that **the system is easy to extend with new billers without touching existing modules.**

**Acceptance criteria**
1. **Given** a new biller must be added, **when** the team adds it, **then** only a new integration (adapter) and configuration are added, and existing modules are unchanged. **(Hard case #8)**
2. **Given** ElectroCo (REST, JSON), AquaCo (SOAP-style XML over HTTP) and TopUpNet (REST, JSON, asynchronous), **when** the payment module requests an inquiry or a payment, **then** it gets the result through the biller's adapter without knowing the biller's protocol or format.
3. **Given** a live biller does not answer within 10 seconds, **when** the adapter reports the timeout, **then** the payment becomes Unknown and is re-queried by the retry rules.

#### US-26 (optional): Pay internet bills through NetCo by daily batch
- **Linked FR:** FR-15 (NetCo is optional)
- **Priority:** Could

**Story:** As a **customer (basic or verified)**, I want to **pay internet bills through NetCo** so that **my internet payment reaches NetCo even though it only accepts a daily batch file.**

**Acceptance criteria**
1. **Given** NetCo is supported, **when** the daily batch runs, **then** PayLink uploads one CSV file with that day's payments to NetCo.
2. **Given** PayLink has uploaded a payment file, **when** the result file arrives the next morning, **then** PayLink updates each listed payment to Completed or Failed.
3. **Given** NetCo has no live inquiry, **when** I select NetCo, **then** no live inquiry is sent to NetCo.
### 3.5 Fees and Commissions

### 3.6 Notifications

### 3.7 Fraud Checks

### 3.8 Support, Admin, Audit and Reconciliation

## 4. Non-functional requirements

| ID | Quality | Requirement | How measured |
|---|---|---|---|

## 5. Priorities (MoSCoW summary)

## 6. Ambiguities and decisions

| # | Source in brief | Question | Options | Decision | Reason |
|---|---|---|---|---|---|
| 1 | FR-4 / 2.1 | Does an agent need their own registered account to accept cash top-ups for a customer? | (a) yes, registered agent account (b) any shop can do it | | |
| 2 | FR-2 | Who upgrades a customer to verified, and what does the customer need to provide? | (a) support/admin approves manually (b) automatic after submitting ID | | |
| 3 | FR-4 / 2.6 | Do the daily limits apply to wallet top-ups, or only to bill payments? | (a) payments only (b) both | | |
| 4 | FR-1 | Which details are required to register? | (a) name, mobile, password (b) also national ID | | |
| 5 | FR-4 / 2.6 | Is there a fee on wallet top-ups? (The 1.5% fee is for mobile top-up bills, not wallet funding.) | (a) no fee (b) a fee | | |
| 6 | 2.6 | Does the daily limit reset at midnight Cairo time or after a rolling 24 hours? | (a) midnight Cairo (b) rolling 24h | | |
| 7 | 2.6 | Does the service fee count toward the daily limit? | (a) amount only (b) amount + fee | | |
| 7 | 2.4, 3.1 Biller Catalog | Which input fields do AquaCo and NetCo require? The brief names only meter number and phone number. | Meter number for AquaCo, account number for NetCo / team defines them | | |
| 8 | FR-6, FR-7 | Are disabled billers hidden from customers or shown as unavailable? | Hidden / shown but cannot be selected | | |
| 9 | FR-6 | Can an admin re-enable a disabled biller or service? | Yes / no, add a new one instead | | |
| 10 | FR-6 | What happens to payments already in progress when a biller is disabled? | They continue normally / they are stopped | | |
| 11 | 3.1 Biller Catalog, 2.6 | How do a service's min and max amounts relate to the global 5–10,000 EGP range? | The stricter of the two applies / catalog values must fall inside the global range | | |
| 12 | FR-18, 2.6 | Does the daily limit count only Completed payments, or also held and Unknown ones? | Completed only / Completed + held + Unknown | | |
| 13 | FR-18, 2.5 | Is exactly 5 or 10,000 EGP allowed, and is an over-limit request a Rejected payment or refused before a payment is created? | Limits inclusive or exclusive / Rejected payment record or refused before creation | | |
| 14 | 2.4 TopUpNet, 2.5 | After TopUpNet replies "accepted", what state is the payment in until the callback arrives? | SentToBiller / Unknown | | |
| 15 | 2.6 Retries, FR-13 | Are the 1, 5 and 15 minutes counted from when the payment became Unknown, or from the previous retry? | From becoming Unknown / from the previous retry | | |
| 16 | 2.4 AquaCo | Should PayLink stop an AquaCo payment above the bill amount before calling AquaCo? | Check before calling / let AquaCo refuse and mark Failed | | |
| 17 | 2.5, FR-13 | If a re-query shows the biller has no record of the payment, can it become Failed or must it wait for reconciliation? | Becomes Failed / stays Unknown until reconciliation | | |
| 18 | 2.4 TopUpNet, 2.6 Biller timeout | Does the 10-second timeout apply to TopUpNet's "accepted" reply, and what happens if the callback never arrives? | Timeout applies to the reply; a missing callback makes it Unknown and starts retries / no timeout, wait for reconciliation | | |
| 19 | FR-14, hard case 6 | What happens if a callback contradicts the first one ("failed" after "success") or arrives for a payment that is already final? | Ignore and log it for support / flag it in the reconciliation report | | |
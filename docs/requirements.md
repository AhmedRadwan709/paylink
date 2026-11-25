# PayLink — Requirements Pack

## 1. Problem summary

PayLink is a company in Egypt, similar to Fawry or Vodafone Cash, that helps people pay their monthly bills through its mobile app or at small shops called agents. Customers use it to save time instead of waiting in long lines at the electricity office, and billers use it to receive their money quickly and without mistakes. PayLink earns a small service fee on each payment and shares part of it with the agent who made the payment as a commission. Because it holds customers' money in wallets, any mistake is serious: if a customer is charged twice or charged for a payment the biller never received, customers stop trusting PayLink, the company loses money, and it can get in trouble with the authorities. That is why management wants a new backend that never makes mistakes with money, allows new billers to be added easily, and keeps working when traffic is at its highest at the start of the month.

In Phase 1, we are working on three parts. The requirements pack contains the problem summary, the stakeholder list, the user stories with acceptance criteria, the non-functional requirements, the priorities and the list of ambiguity questions. The design pack contains five diagrams: use-case, domain class, sequence, state and ER. The DevOps foundation is a private GitHub repository with a protected main branch, a Docker setup that starts the app and the database with one command, and a CI pipeline that builds, lints and tests every pull request.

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
1. **Given** my account is Basic, **when** I submit my national ID, **then** my verification level changes to "Verified" and the time is recorded.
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
3. **Given** the simulated card payment fails or the amount is zero or negative, **when** I attempt a top-up, **then** my balance is unchanged and I receive a clear error (HTTP 422).
4. **Given** I send a valid top-up request to the API, **when** the top-up succeeds, **then** the API returns HTTP 201 with the exact EGP amount and one ledger entry is created.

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
3. **Given** I confirm a payment through the API, **when** the payment is created, **then** the API returns HTTP 201 with the payment reference, the EGP total and the payment's current state.

#### US-13: Repeated requests return the original result
- **Linked FR:** FR-10
- **Priority:** Must

**Story:** As a **customer (basic or verified)**, I want a **repeated request with the same idempotency key to return the original result** so that **I am never charged twice for one payment.**

**Acceptance criteria**
1. **Given** the mobile app sends the same payment twice because the network was slow, **when** the second request arrives with the same idempotency key, **then** there is one payment and one charge, and the second request returns the first result. **(Hard case #1)**
2. **Given** my original payment is already Completed, **when** a request with the same key arrives later, **then** it returns the Completed result and creates no new payment or hold.
3. **Given** my original payment ended Rejected, **when** a request with the same key arrives, **then** it returns the Rejected result and creates no new payment or hold.
4. **Given** a request repeats an idempotency key that was already used, **when** the API handles it, **then** it returns HTTP 200 with the original payment's result, and no new ledger entry or charge is created.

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
#### US-27: Fixed fee for electricity and water
- **Linked FR:** FR-16
- **Priority:** Must

**Story:** As a **customer (basic or verified)**, I want to **be charged a fixed fee of 2.50 EGP for electricity and water bills** so that **I know the exact fee and total before paying.**

**Acceptance criteria**
1. **Given** my ElectroCo bill is 350.00 EGP, **when** I run the inquiry, **then** the fee is 2.50 EGP and the total is 350.00 + 2.50 = 352.50 EGP.
2. **Given** my AquaCo bill is 120.00 EGP, **when** I run the inquiry, **then** the fee is 2.50 EGP and the total is 120.00 + 2.50 = 122.50 EGP.
3. **Given** my AquaCo bill is 1,000.00 EGP, **when** I run the inquiry, **then** the fee is still 2.50 EGP (it does not change with the amount) and the total is 1,000.00 + 2.50 = 1,002.50 EGP.
4. **Given** I pay the 120.00 EGP water bill (total 122.50 EGP held), **when** AquaCo refuses the payment, **then** the payment becomes Failed, all 122.50 EGP is released to my wallet, and no fee income is credited to PayLink.

#### US-28: Percentage fee for mobile top-up
- **Linked FR:** FR-16
- **Priority:** Must

**Story:** As a **customer (basic or verified)**, I want the **mobile top-up fee to be 1.5% of the amount, with a minimum of 1 EGP** so that **I know the exact fee and total before paying.**

**Acceptance criteria**
1. **Given** I top up 100.00 EGP, **when** the fee is calculated, **then** the fee is 100.00 × 1.5% = 1.50 EGP and the total is 101.50 EGP.
2. **Given** I top up 50.00 EGP, **when** the fee is calculated, **then** 50.00 × 1.5% = 0.75 EGP is below the minimum, so the fee is 1.00 EGP and the total is 51.00 EGP.
3. **Given** I top up 5.00 EGP (the minimum single payment), **when** the fee is calculated, **then** 5.00 × 1.5% = 0.075 EGP is below the minimum, so the fee is 1.00 EGP and the total is 6.00 EGP.
4. **Given** I pay a 100.00 EGP top-up (total 101.50 EGP held), **when** TopUpNet calls back with "failed", **then** all 101.50 EGP is released to my wallet and no fee income is credited.

#### US-29: Tiered fee for internet bills
- **Linked FR:** FR-16
- **Priority:** Must

**Story:** As a **customer (basic or verified)**, I want the **internet bill fee to be 2 EGP up to 200 EGP and 4 EGP above** so that **I know the exact fee and total before paying.**

**Acceptance criteria**
1. **Given** my internet bill is 150.00 EGP, **when** the fee is calculated, **then** the fee is 2.00 EGP and the total is 152.00 EGP.
2. **Given** my internet bill is exactly 200.00 EGP, **when** the fee is calculated, **then** the fee is 2.00 EGP (the "up to 200" tier) and the total is 202.00 EGP.
3. **Given** my internet bill is 200.01 EGP, **when** the fee is calculated, **then** the fee is 4.00 EGP (the "above 200" tier) and the total is 204.01 EGP.
4. **Given** I pay a 250.00 EGP internet bill (total 254.00 EGP held), **when** the result file shows the payment failed, **then** all 254.00 EGP is released to my wallet and no fee income is credited.

#### US-30: Promotion period with zero fee
- **Linked FR:** FR-16
- **Priority:** Must

**Story:** As a **customer (basic or verified)**, I want to **pay no fee for the chosen biller during a promotion period** so that **I save money while the promotion runs.**

**Acceptance criteria**
1. **Given** a promotion for ElectroCo is configured with start and end dates that include today, **when** I pay a 350.00 EGP electricity bill, **then** the fee is 0.00 EGP and the total is 350.00 EGP (instead of 352.50 EGP).
2. **Given** the promotion for ElectroCo has ended, **when** I pay the same 350.00 EGP bill, **then** the normal fee of 2.50 EGP applies and the total is 352.50 EGP.
3. **Given** the promotion is configured for ElectroCo only, **when** I pay a 120.00 EGP AquaCo water bill during the period, **then** the normal fee of 2.50 EGP applies and the total is 122.50 EGP.

#### US-31: Agent pays on behalf of a customer
- **Linked FR:** FR-17
- **Priority:** Should

**Story:** As an **agent**, I want to **pay a bill on behalf of a customer** so that **customers without the app can pay at my shop and I can earn commission.**

**Acceptance criteria**
1. **Given** a customer asks me to pay their 350.00 EGP ElectroCo bill, **when** I submit the payment, **then** the payment follows the same life cycle as any other payment, with a fee of 2.50 EGP and a total of 352.50 EGP. The customer must be registered; the amount is debited from my agent wallet.
2. **Given** I submit a payment on behalf of a customer, **when** the biller refuses it, **then** the payment becomes Failed and I earn no commission.

#### US-32: Agent commission credited on completion
- **Linked FR:** FR-17
- **Priority:** Should

**Story:** As an **agent**, I want to **earn 40% of the service fee, credited to my wallet when the payment completes** so that **I am paid correctly for the payments I make.**

**Acceptance criteria**
1. **Given** I pay a 350.00 EGP electricity bill (fee 2.50 EGP) for a customer, **when** the payment completes, **then** 2.50 × 40% = 1.00 EGP is credited to my wallet with a ledger entry.
2. **Given** I pay a 100.00 EGP mobile top-up (fee 1.50 EGP), **when** the payment completes, **then** 1.50 × 40% = 0.60 EGP is credited to my wallet.
3. **Given** I pay a 5.00 EGP mobile top-up (fee 1.00 EGP, the minimum), **when** the payment completes, **then** 1.00 × 40% = 0.40 EGP is credited to my wallet.
4. **Given** a payment I made is Failed, Rejected or Unknown, **when** I check my wallet, **then** no commission has been credited. It is credited only when the payment becomes Completed.
### 3.6 Notifications
#### US-33: Message on payment completion
- **Linked FR:** FR-22
- **Priority:** Must

**Story:** As a **customer (basic or verified)**, I want to **receive an SMS and a push message when my payment completes** so that **I have a receipt and know the biller received my money.**

**Acceptance criteria**
1. **Given** the biller confirms my 350.00 EGP ElectroCo payment (total 352.50 EGP), **when** the payment becomes Completed, **then** I receive one SMS and one push message about the completion.
2. **Given** my payment was Unknown and the biller later confirms it, **when** the payment becomes Completed, **then** I receive the SMS and push message at that point.
3. **Given** the push message cannot be delivered, **when** my payment completes, **then** the payment stays Completed and my balance is unchanged.

#### US-34: Message on payment failure
- **Linked FR:** FR-22
- **Priority:** Must

**Story:** As a **customer (basic or verified)**, I want to **receive an SMS and a push message when my payment fails** so that **I know I was not charged and why the payment failed.**

**Acceptance criteria**
1. **Given** AquaCo refuses my payment with an error code, **when** the payment becomes Failed and the hold is released, **then** I receive an SMS and a push message with a clear reason. **(Hard case #3)**
2. **Given** my payment becomes Failed after being Unknown (the biller later refuses, or reconciliation finds no payment), **when** the state changes, **then** I receive the SMS and push message.
3. **Given** the push message cannot be delivered, **when** my payment fails, **then** the payment stays Failed and my released funds are unchanged.

#### US-35: Retry failed notifications
- **Linked FR:** FR-23
- **Priority:** Should

**Story:** As a **customer (basic or verified)**, I want a **failed notification to be retried 3 times** so that **a temporary problem does not stop me from getting my receipt.**

**Acceptance criteria**
1. **Given** the SMS for my completed payment fails to send, **when** the failure is detected, **then** PayLink retries the SMS up to 3 times.
2. **Given** the first retry succeeds, **when** the SMS is delivered, **then** no further retries are made.
3. **Given** the 3rd retry also fails, **when** the failure is detected, **then** no 4th retry is made.

#### US-36: Mark notifications undelivered without affecting the payment
- **Linked FR:** FR-23
- **Priority:** Should

**Story:** As **PayLink management**, I want a **notification that still fails after 3 retries to be marked undelivered** so that **notification problems never affect payments or money.**

**Acceptance criteria**
1. **Given** the SMS provider is down when a payment completes, **when** the SMS fails, **then** the payment still completes, the SMS is retried, and it is finally marked undelivered. **(Hard case #5)**
2. **Given** an SMS has failed 3 retries, **when** the last retry fails, **then** the notification is marked undelivered.
3. **Given** a notification is marked undelivered, **when** I check the payment, **then** its state, the customer's balance and the ledger are unchanged.
### 3.7 Fraud Checks
#### US-37: Velocity rule threshold
- **Linked FR:** FR-19
- **Priority:** Should

**Story:** As **PayLink management**, I want an **account that makes more than 5 payments in 60 seconds to be blocked for 10 minutes** so that **rapid repeated payments from one account are stopped.**

**Acceptance criteria**
1. **Given** an account makes payments at 10:00:00, 10:00:10, 10:00:20, 10:00:30 and 10:00:40 (5 in 60 seconds), **when** the 5th payment is submitted, **then** the velocity rule does not block it and the account is not blocked.
2. **Given** the same account submits a 6th payment at 10:00:50 (6 within 60 seconds), **when** the fraud checks run, **then** the account is blocked for 10 minutes, until 10:10:50, and the payment is Rejected.
3. **Given** an account makes 5 payments, **when** the 6th payment is submitted at 10:01:15, more than 60 seconds after the 1st, **then** the velocity rule does not block it.

#### US-38: Velocity block lasts 10 minutes
- **Linked FR:** FR-19
- **Priority:** Should

**Story:** As a **customer (basic or verified)**, I want the **velocity block to last 10 minutes and then end** so that **I can pay again without contacting anyone.**

**Acceptance criteria**
1. **Given** my account was blocked by the velocity rule at 10:00:50, **when** I submit a payment at 10:05:00, **then** the payment is Rejected, no money is held and the biller is not called.
2. **Given** my account was blocked by the velocity rule at 10:00:50, **when** I submit a payment at 10:11:00 (more than 10 minutes later), **then** the blocked-account check no longer rejects it and the payment is processed normally.

#### US-39: Block an account
- **Linked FR:** FR-21
- **Priority:** Should

**Story:** As a **support employee**, I want to **block an account** so that **I can stop payments from an account when I handle a customer problem.**

**Acceptance criteria**
1. **Given** an account is not blocked, **when** I block it, **then** the account is marked blocked.
2. **Given** an account is blocked by me, **when** its owner submits a payment, **then** the payment is Rejected, no money is held and the biller is not called.
3. **Given** I am not a support employee, **when** I try to block an account, **then** the request is refused and the account is unchanged.

#### US-40: Unblock an account
- **Linked FR:** FR-21
- **Priority:** Should

**Story:** As a **support employee**, I want to **unblock an account** so that **the customer can pay again once the problem is resolved.**

**Acceptance criteria**
1. **Given** an account is blocked by a support employee, **when** I unblock it, **then** the account is no longer blocked.
2. **Given** I have unblocked an account, **when** its owner submits a payment, **then** the blocked-account check passes and the payment is processed normally.
3. **Given** I am not a support employee, **when** I try to unblock an account, **then** the request is refused and the account stays blocked.
### 3.8 Support, Admin, Audit and Reconciliation
#### US-41: Search a payment by reference
- **Linked FR:** FR-20
- **Priority:** Must

**Story:** As a **support employee**, I want to **search a payment by its reference** so that **I can find any payment a customer asks about.**

**Acceptance criteria**
1. **Given** a payment exists with a reference, **when** I search for that reference, **then** I find that payment.
2. **Given** no payment has the reference I enter, **when** I search, **then** I see a clear "not found" result and no payment is shown.
3. **Given** I am not a support employee, **when** I try to search by reference, **then** the request is refused and no payment is shown.

#### US-42: See a payment's full history
- **Linked FR:** FR-20
- **Priority:** Must

**Story:** As a **support employee**, I want to **see the full history of a payment** so that **I can explain to a customer exactly what happened to their money.**

**Acceptance criteria**
1. **Given** an ElectroCo payment timed out and was later confirmed, **when** I open it, **then** I see the states it passed through in order: Initiated, FundsHeld, SentToBiller, Unknown, Completed.
2. **Given** an AquaCo payment was refused, **when** I open it, **then** I see Initiated, FundsHeld, SentToBiller, Failed, Refunded.
3. **Given** a payment failed the fraud checks, **when** I open it, **then** I see Initiated, Rejected, with no hold and no biller call.

#### US-43: Edit fee values without redeploying
- **Linked FR:** FR-24
- **Priority:** Should

**Story:** As an **admin**, I want to **edit fee values** so that **I can change fees without redeploying the system.**

**Acceptance criteria**
1. **Given** the electricity and water fee is currently 2.50 EGP, **when** I save a new value, **then** payments calculated after the change use the new fee, with no redeployment.
2. **Given** the mobile top-up fee is 1.5% with a 1 EGP minimum, or the internet fee is 2 EGP up to 200 and 4 EGP above, **when** I edit those values and save, **then** later payments use the edited values.
3. **Given** I am not an admin, **when** I try to edit a fee value, **then** the request is refused and the value is unchanged.

#### US-44: Edit limit values without redeploying
- **Linked FR:** FR-24
- **Priority:** Should

**Story:** As an **admin**, I want to **edit limit values** so that **I can change limits without redeploying the system.**

**Acceptance criteria**
1. **Given** the daily limit is 5,000 EGP for basic accounts and 30,000 EGP for verified accounts, **when** I save new values, **then** later payments are checked against the new daily limits, with no redeployment.
2. **Given** the single-payment range is 5 EGP to 10,000 EGP, **when** I edit and save the range, **then** later payments are checked against the new range.
3. **Given** I am not an admin, **when** I try to edit a limit value, **then** the request is refused and the value is unchanged.

#### US-45: Audit log of every money movement
- **Linked FR:** FR-25
- **Priority:** Must

**Story:** As the **regulator**, I want **every money movement written to an audit log** so that **customer funds are protected and every movement is traceable and auditable.**

**Acceptance criteria**
1. **Given** a customer pays an ElectroCo bill of 350.00 EGP with a 2.50 EGP fee, **when** the money moves (hold of 352.50 EGP, final charge, fee income of 2.50 EGP), **then** each movement is written to the audit log.
2. **Given** an agent's payment completes with a fee of 2.50 EGP, **when** the commission of 1.00 EGP (40%) is credited to the agent's wallet, **then** that movement is written to the audit log.
3. **Given** a payment fails and its hold is released to the wallet, **when** the release happens, **then** the release is written to the audit log, so the whole movement can be traced.

#### US-46: Audit log of every admin action
- **Linked FR:** FR-25
- **Priority:** Must

**Story:** As **PayLink management**, I want **every admin action written to an audit log** so that **changes to billers, fees and limits can be traced to who made them.**

**Acceptance criteria**
1. **Given** an admin adds, edits or disables a biller or service, **when** the action is saved, **then** an audit log entry records the admin and what was changed.
2. **Given** an admin changes a fee or limit value, **when** the change is saved, **then** an audit log entry records the admin and the change.
3. **Given** someone who is not an admin tries to change a fee or limit, **when** the request is refused, **then** the value is unchanged and no change is recorded as applied.

#### US-47: Daily reconciliation report from the settlement file
- **Linked FR:** FR-26
- **Priority:** Should

**Story:** As a **support employee**, I want the system to **compare each settlement file with PayLink's records and produce a daily difference report** so that **I can review any difference.**

**Acceptance criteria**
1. **Given** ElectroCo sends a settlement file listing every payment it received, **when** the nightly reconciliation runs, **then** PayLink compares it with its own records and the report lists any difference.
2. **Given** the settlement file and PayLink's records agree, **when** the reconciliation finishes, **then** the report shows no differences.
3. **Given** the settlement file lists a payment that PayLink has as Failed, **when** the reconciliation runs, **then** the difference is flagged in the report for support to review. **(Hard case #7)**

#### US-48: Request a refund of a completed payment
- **Linked FR:** FR-27
- **Priority:** Could

**Story:** As a **customer (basic or verified)**, I want to **request a refund of a completed payment** so that **I can get my money back when a payment should not have been made.**

**Acceptance criteria**
1. **Given** my payment is Completed, **when** I request a refund, **then** the request is recorded as waiting for support approval and no money moves until support approves it.
2. **Given** my payment is not Completed (for example Failed, Rejected or Unknown), **when** I request a refund, **then** the request is refused.
3. **Given** a payment belongs to another customer, **when** I try to request a refund for it, **then** the request is refused.

*Note: deferred to Phase 2 (FR-27 is a Could). See ambiguity row 28.*

#### US-49: Approve a refund request
- **Linked FR:** FR-27
- **Priority:** Could

**Story:** As a **support employee**, I want to **approve a customer's refund request** so that **the customer is refunded only after a human check.**

**Acceptance criteria**
1. **Given** a refund request is waiting for approval, **when** I approve it, **then** the refund is processed and the customer's wallet is credited with a ledger entry and an audit log entry.
2. **Given** a refund request is already approved, **when** I try to approve it again, **then** no second refund is made.
3. **Given** I am not a support employee, **when** I try to approve a refund request, **then** the request is refused and nothing is refunded.

*Note: deferred to Phase 2 (FR-27 is a Could). See ambiguity row 28.*

#### US-50: View daily totals
- **Linked FR:** FR-28
- **Priority:** Could

**Story:** As an **admin**, I want to **view daily totals of payments, fees earned, commissions paid and failures per biller** so that **I can see how the business performed each day.**

**Acceptance criteria**
1. **Given** in one day two ElectroCo payments completed (350.00 EGP with an agent, 100.00 EGP without), each with a 2.50 EGP fee, and one AquaCo payment failed, **when** I open that day's totals, **then** I see fees earned of 5.00 EGP, commissions paid of 1.00 EGP, and 1 failure for AquaCo.
2. **Given** a day with no payments, **when** I open its totals, **then** all totals show zero.
3. **Given** I am not an admin, **when** I try to view the daily totals, **then** the request is refused.

## 4. Non-functional requirements
| ID | Quality | Requirement | How measured |
|---|---|---|---|
| NFR-01 | Correctness | The system produces zero double charges and zero negative balances in the concurrency and duplicate tests. | A pytest integration test sends the same payment twice (hard case #1), two payments at the same moment when the balance covers only one (hard case #4), and the TopUpNet callback twice (hard case #6). It runs in GitHub Actions on every pull request and passes only if the database shows 0 payments charged more than once and 0 wallets with a negative balance. |
| NFR-02 | Performance | The system sustains 100 payments per second for 1 minute against the mock billers. | A Locust load test runs against the app, PostgreSQL and the mock billers in Docker Compose, as a separate workflow (not on every pull request). It passes only if the Locust report shows at least 100 payments per second for the full minute. |
| NFR-03 | Resilience | A biller outage does not stop payments to other billers. | A pytest integration test in CI switches off the ElectroCo mock and then submits payments to AquaCo. It passes only if every AquaCo payment reaches Completed while ElectroCo is down. |
| NFR-04 | Modifiability | Adding a biller touches only the Biller Integration module and configuration. | The team adds a dummy biller (new adapter plus configuration) in a pull request, as in hard case #8. It passes only if the pull request's changed files are all inside the Biller Integration module and configuration, and all existing tests still pass. |
| NFR-05 | Auditability | 100% of money movements have an audit record with who, when and why. | A pytest integration test in CI runs the money-moving scenarios (including hard cases #1, #3, #4 and #6), then compares every ledger entry with the audit log. It passes only if 0 money movements have no audit record and 0 audit records are missing who, when or why. |
| NFR-06 | Testability | At least 70% line coverage on domain logic, measured in CI. | pytest-cov runs in GitHub Actions on every pull request with a minimum of 70% on the domain-logic package. It passes only if the reported line coverage is 70% or higher; otherwise the pipeline fails. |

## 5. Priorities (MoSCoW summary)
Priorities are taken directly from the requirement table in the brief (section 3.2) and were not changed.

| Module | Must | Should | Could |
|---|---|---|---|
| 3.1 Accounts and Wallet | 4 | 1 | 0 |
| 3.2 Biller Catalog | 5 | 0 | 0 |
| 3.3 Payment Processing | 10 | 0 | 0 |
| 3.4 Biller Integration | 5 | 0 | 1 |
| 3.5 Fees and Commissions | 4 | 2 | 0 |
| 3.6 Notifications | 2 | 2 | 0 |
| 3.7 Fraud Checks | 0 | 4 | 0 |
| 3.8 Support, Admin, Audit and Reconciliation | 4 | 3 | 3 |
| **Total (50 stories)** | **34** | **12** | **4** |

**Must:** US-01, US-03 to US-25, US-27 to US-30, US-33, US-34, US-41, US-42, US-45, US-46

**Should:** US-02, US-31, US-32, US-35, US-36, US-37, US-38, US-39, US-40, US-43, US-44, US-47

**Could:** US-26, US-48, US-49, US-50

**Won't (this project):** none

Payment Processing and the wallet are the foundation of PayLink. If anything goes wrong, such as a customer being charged twice or charged for a payment the biller never received, the company loses trust and money and may face regulators. That is why they have the most Musts. The Should stories add extra protection and convenience, for example the velocity rule, editing fees and limits without redeploying, and comparing PayLink's payments with the settlement file to spot differences. Without them, a customer can still pay a bill correctly. The Could stories come last because NetCo is optional in the brief and the refund stories depend on a decision deferred to Phase 2 (row 28), since the brief says a Completed payment is final. In Phase 2 we will build the Musts first, then the Shoulds, and the Coulds only if there is time left.

## 6. Ambiguities and decisions

| # | Source in brief | Question | Options | Decision | Reason |
|---|---|---|---|---|---|
| 1 | FR-4 / 2.1 | Does an agent need their own registered account to accept cash top-ups for a customer? | (a) yes, registered agent account (b) any shop can do it | (a) Registered agent account with its own wallet | Commission is credited to the agent's wallet (2.6), so the agent needs an account |
| 2 | FR-2 | Who upgrades a customer to verified, and what does the customer need to provide? | (a) support/admin approves manually (b) automatic after submitting ID | (b) Automatic after the customer submits their national ID; the time is recorded in verifiedAt | The use-case diagram links the upgrade to the customer only, and the class diagram stores verifiedAt |
| 3 | FR-4 / 2.6 | Do the daily limits apply to wallet top-ups, or only to bill payments? | (a) payments only (b) both | (a) Payments only | 2.6 calls it the "daily payment limit" |
| 4 | FR-1 | Which details are required to register? | (a) name, mobile, password (b) also national ID | Name and mobile number; no national ID at registration | Matches the Customer class and customers table (name, mobile number); the ID is only needed for the upgrade (row 2) |
| 5 | FR-4 / 2.6 | Is there a fee on wallet top-ups? (The 1.5% fee is for mobile top-up bills, not wallet funding.) | (a) no fee (b) a fee | (a) No fee | 2.6 lists fees only for bill payments |
| 6 | 2.6 | Does the daily limit reset at midnight Cairo time or after a rolling 24 hours? | (a) midnight Cairo (b) rolling 24h | (a) Midnight Cairo time | "Daily" means a calendar day, and it is simpler to explain and test |
| 7 | 2.4, 3.1 Biller Catalog | Which input fields do AquaCo and NetCo require? The brief names only meter number and phone number. | Meter number for AquaCo, account number for NetCo / team defines them | Meter number for AquaCo, account number for NetCo | Input fields are catalog data (FR-6), so an admin can change them later |
| 8 | FR-6, FR-7 | Are disabled billers hidden from customers or shown as unavailable? | Hidden / shown but cannot be selected | Hidden | Simplest for customers and matches US-09 |
| 9 | FR-6 | Can an admin re-enable a disabled biller or service? | Yes / no, add a new one instead | Yes | Disabling is temporary; adding a new biller would split its payment history |
| 10 | FR-6 | What happens to payments already in progress when a biller is disabled? | They continue normally / they are stopped | They continue normally | The biller may already have the request; stopping them would break the life cycle (FR-11) |
| 11 | 3.1 Biller Catalog, 2.6 | How do a service's min and max amounts relate to the global 5–10,000 EGP range? | The stricter of the two applies / catalog values must fall inside the global range | Catalog values must fall inside the global range, and the stricter one applies | The global rule in 2.6 must always hold |
| 12 | FR-18, 2.6 | Does the daily limit count only Completed payments, or also held and Unknown ones? | Completed only / Completed + held + Unknown | Completed + held + Unknown | Otherwise a customer could pass the limit by sending many payments at once |
| 13 | FR-18, 2.5 | Is exactly 5 or 10,000 EGP allowed, and is an over-limit request a Rejected payment or refused before a payment is created? | Limits inclusive or exclusive / Rejected payment record or refused before creation | Inclusive (5 and 10,000 are allowed); an over-limit request becomes a Rejected payment | "Minimum and maximum" are allowed values; 2.5 has a Rejected state, and the record helps support (FR-20) |
| 14 | 2.4 TopUpNet, 2.5 | After TopUpNet replies "accepted", what state is the payment in until the callback arrives? | SentToBiller / Unknown | SentToBiller | TopUpNet answered; Unknown is only for no answer within the timeout (2.5) |
| 15 | 2.6 Retries, FR-13 | Are the 1, 5 and 15 minutes counted from when the payment became Unknown, or from the previous retry? | From becoming Unknown / from the previous retry | From when it became Unknown | Matches "after 1, 5 and 15 minutes" and is easy to test |
| 16 | 2.4 AquaCo | Should PayLink stop an AquaCo payment above the bill amount before calling AquaCo? | Check before calling / let AquaCo refuse and mark Failed | Let AquaCo refuse and mark it Failed | The brief lists this as AquaCo behaviour we must handle; the hold is released (US-24) |
| 17 | 2.5, FR-13 | If a re-query shows the biller has no record of the payment, can it become Failed or must it wait for reconciliation? | Becomes Failed / stays Unknown until reconciliation | Stays Unknown until reconciliation | 2.5 allows Unknown → Failed only on refusal or reconciliation; we never refund money the biller may have |
| 18 | 2.4 TopUpNet, 2.6 Biller timeout | Does the 10-second timeout apply to TopUpNet's "accepted" reply, and what happens if the callback never arrives? | Timeout applies to the reply; a missing callback makes it Unknown and starts retries / no timeout, wait for reconciliation | The 10-second timeout applies to the "accepted" reply; a missing callback leaves the payment SentToBiller and it appears in the reconciliation report | The brief gives the callback no time limit ("minutes later") |
| 19 | FR-14, hard case 6 | What happens if a callback contradicts the first one ("failed" after "success") or arrives for a payment that is already final? | Ignore and log it for support / flag it in the reconciliation report | Ignore and log it for support | Final states cannot change (2.5), and hard case 6 says ignore and log |
| 20 | 2.6 Rounding, FR-16 | Exact decimals are required, but how are fees and commissions rounded (e.g. 1.5% of 123.45 = 1.85175)? | Round to 2 decimals half-up / half-even (banker's) / round fee and commission separately | Round to 2 decimals half-up; round the fee first, then calculate the commission from the rounded fee | EGP has 2 decimals, and the commission should come from the fee actually charged |
| 21 | 2.6 Promotion | Are promotion dates inclusive, in Cairo time, and which fee applies if the promotion ends between inquiry and payment? | Fee at inquiry time / fee at payment time | Dates are inclusive, in Cairo time; the fee at payment time applies | The customer pays the rules in force when the money moves |
| 22 | 2.6 Promotion, Agent commission | During a promotion the fee is 0, so is the agent's commission 0, or does PayLink pay it from its own funds? | Commission 0 / PayLink pays 40% of the normal fee | Commission 0 | 2.6 defines commission as 40% of the fee, and the fee is 0 |
| 23 | FR-17 | When an agent pays for a customer, which wallet is debited and whose limits apply? | Customer's wallet / agent's wallet / agent collects cash; customer's or agent's limits | The customer must be registered; the agent collects cash and the agent's wallet is debited; the payment records both the customer and the agent, and the customer's limits apply | The class and ER diagrams link every payment to a customer and optionally to an agent |
| 24 | FR-22, hard case 2 | Does a Rejected payment count as a "failure" for messages, and is a message sent when a payment becomes Unknown? | Rejected gets a message / only Failed; Unknown gets a "being processed" message / only an app status | Only Failed gets SMS and push; Rejected and Unknown are shown in the app response only | FR-22 says completion and failure; a Rejected payment is answered immediately |
| 25 | FR-23, 2.6 Notification retry | FR-23 says "failed notifications" but 2.6 names only SMS and email. Are push messages retried too? | Retry all channels / retry SMS and email only | Retry SMS and email only | 2.6 gives the exact rule and names only SMS and email |
| 26 | FR-19, 2.6 Velocity rule | Is the 60-second window rolling, and which payments count (all submitted, or only those that passed the other checks)? | Rolling window, all submitted / rolling window, accepted only / fixed minute | Rolling window, all submitted payments count | "In 60 seconds" means any 60-second period, and counting attempts stops abuse |
| 27 | FR-19, FR-21 | Does a block stop only new payments or also top-ups, and can support lift a velocity block early? | Payments only / payments and top-ups; support can / cannot lift it early | Payments and top-ups; support can lift a velocity block early | A blocked account should not move money; support handles customer problems (FR-21) |
| 28 | FR-27 vs 2.5, FR-11 | **Contradiction:** FR-27 refunds a Completed payment, but 2.5 says Completed is final and only Failed leads to Refunded. How is a completed payment refunded? | Add a Completed → Refunded transition / keep the payment Completed and record the refund as a separate reversing ledger entry / drop FR-27 (it is Could) | Deferred: FR-27 is a Could, so it is not designed in Phase 1. The life cycle stays exactly as in section 2.5, and the team decides before building it in Phase 2 | Keeps the life cycle and FR-11 unchanged; the diagrams mark FR-27 as not decided |
| 29 | FR-26, 2.2 step 9 | Only ElectroCo's settlement file is described. Do AquaCo and TopUpNet send settlement files too? | All billers send one / only ElectroCo; team defines the others | Any biller can send a settlement file; ElectroCo's is built first | The diagrams link settlement records to every biller, not only ElectroCo |
| 30 | FR-26, hard case 7 | Which differences go in the report? | In file but Failed in PayLink (hard case 7) / Completed in PayLink but missing from file / in file but unknown to PayLink / different amount | All four | 2.2 step 9 says the report shows any difference |
| 31 | FR-27 | On an approved refund, is the fee refunded and the agent's commission reversed? Can support reject a request? | Full total refunded and commission reversed / bill amount only; support can approve or reject | Deferred with row 28 | FR-27 is not designed in Phase 1, so its refund details are decided together with row 28 in Phase 2 |
| 32 | FR-25, FR-21, FR-27 | Are support employee actions (block, unblock, refund approval) "admin actions" that must go in the audit log? | Yes, log them / no, only admin actions | Yes, log them | They affect accounts and money, so who, when and why must be recorded |
| 33 | FR-28 | Is "payments" a count, an amount or both, and do "failures" include Rejected and Unknown? | Count and amount; Failed only / Failed, Rejected and Unknown | Count and amount; failures are Failed payments only | FR-28 says failures per biller, and Rejected payments never reach a biller |
| 34 | 3.3 Performance | In the load test, does a "payment" count when it is accepted or only when it is Completed, and is any error rate allowed? | Accepted / Completed; 0% errors / a small allowed error rate | Completed, against the ElectroCo mock, with 0 errors | Completed is what "payment" means for the business, and ElectroCo confirms immediately |
| 35 | 2.6 | Does the service fee count toward the daily limit? | (a) amount only (b) amount + fee | (b) Amount + fee | The limit protects the money leaving the customer's wallet |
| 36 | 2.2 step 7, FR-5 | Where is PayLink's fee income recorded? | PayLink system wallet / separate income account | A PayLink system wallet (a wallet with no customer or agent) | Every balance change is a ledger entry (FR-5); the class diagram's Wallet note describes this system wallet |
| 37 | FR-5, FR-12 | What does each ledger entry type do to the available and held balances? | Fixed rule per type / not specified | HOLD: available down, held up; HOLD_RELEASE: held down, available up; CHARGE: held down; TOP_UP and REFUND: available up; FEE_INCOME goes to the system wallet; COMMISSION goes to the agent wallet | Balances are computed from the ledger (FR-5), so each type needs a fixed rule; matches the LedgerEntry note in the class diagram |
| 38 | 2.5, FR-12 | Is a Failed payment set to Refunded in the same step as the hold release? | Same step / a later step | Yes, immediately when the hold is released | The 2.5 event is "hold released to the wallet", and both sequence diagrams do it in one step |
| 39 | FR-10 | Is the idempotency key unique per customer or across the whole system? | Per customer / system-wide | System-wide | The ER diagram marks idempotency_key as unique in the payments table |
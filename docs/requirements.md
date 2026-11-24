PayLink — Requirements Pack
1. Problem summary
PayLink is a digital wallet and utility bill payment platform operating in EGP for basic and verified customers, agents, and billers (ElectroCo, AquaCo, TopUpNet, and NetCo). It addresses payment reliability, duplicate transaction prevention (idempotency), safe fund holding and release on failures or timeouts, accurate fee and agent commission calculation, and full auditability through an append-only ledger.
2. Stakeholders
StakeholderRoleMain concernsRelated FRsCustomer (basic)Person who registers and pays utility bills from a wallet through the mobile appPaying quickly without queuing; seeing the exact amount, fee and total before paying; never being charged twice or charged for a payment the biller never received; receiptsFR-1, FR-3, FR-4, FR-7, FR-8, FR-9, FR-10, FR-12, FR-22, FR-27Verified customerCustomer upgraded to a higher verification levelHigher daily limit (30,000 instead of 5,000 EGP); same correctness guaranteesFR-2, FR-18AgentSmall shop with a PayLink terminal that pays bills for customers and accepts cash top-upsEarning the 40% commission on the service fee; commission credited correctly when a payment completesFR-4, FR-17Biller (ElectroCo, AquaCo, TopUpNet, NetCo)Utility company that issues bills and receives paymentsBeing paid fast and correctly; correct references; settlement files matching PayLink's recordsFR-8, FR-14, FR-15, FR-26AdminPayLink employee who manages the catalogue and configurationAdding, editing and disabling billers and services; changing fees and limits without redeploying; seeing daily totalsFR-6, FR-24, FR-28Support employeePayLink employee who handles customer problemsFinding any payment by reference with its full history; blocking and unblocking accounts; reviewing reconciliation differences; approving refundsFR-20, FR-21, FR-26, FR-27PayLink managementOwners of the businessFee income and agent costs; customer trust; a system that is correct with money, easy to extend with new billers and ready for the busiest day of the monthFR-16, FR-28RegulatorAuthority overseeing companies that hold customer moneyCustomer funds protected; every money movement traceable and auditableFR-5, FR-25SMS / email / push notification providerExternal services that deliver receipts and failure messagesReceiving messages to send; failures handled without affecting paymentsFR-22, FR-23
Only stakeholders named in the brief are listed. The card payment provider and the development team were left out because the brief only implies them.
3. User stories
3.1 Accounts and Wallet
US-01: Register with basic verification
- Linked FR: FR-1 · Priority: Must
Story: As a customer, I want to register and receive a basic verification level so that I can start using my wallet within the basic limits.
Acceptance criteria
1. Given I am not registered, when I submit valid registration details, then my account and an empty wallet are created with verification level "Basic".
2. Given a mobile number is already registered, when I try to register with it, then the request is rejected with an "already registered" error and no account is created.
3. Given my account is Basic, when I make bill payments, then my daily payment limit is 5,000 EGP.
US-02: Upgrade to verified
- Linked FR: FR-2 · Priority: Should
Story: As a customer, I want to be upgraded to verified so that my daily payment limit is raised.
Acceptance criteria
1. Given my account is Basic, when I am upgraded to Verified, then my verification level changes to "Verified" and the change is recorded with a timestamp.
2. Given my account is Verified, when I make bill payments, then my daily limit is 30,000 EGP and each single payment must still be between 5 and 10,000 EGP.
3. Given my upgrade is not completed, when I make payments, then my account stays Basic and the 5,000 EGP daily limit still applies.
US-03: View wallet balance and transaction history
- Linked FR: FR-3 · Priority: Must
Story: As a customer, I want to view my available and held balances and my transaction history so that I know what I can spend and can track my money.
Acceptance criteria
1. Given I am logged in, when I open my wallet, then I see my available balance and my held balance as two separate amounts in EGP.
2. Given I have past transactions, when I open my history, then I see them newest first, each with date, type, amount, status and payment reference.
3. Given another customer's wallet, when I try to view its balance or history, then the request is refused and nothing is shown.
US-04: Top up the wallet
- Linked FR: FR-4 · Priority: Must
Story: As a customer, I want to top up my wallet by simulated card or agent cash so that I have funds to pay bills.
Acceptance criteria
1. Given I choose a simulated card top-up, when the simulated payment succeeds, then my available balance increases by exactly the top-up amount and the top-up appears in my history.
2. Given I choose agent cash, when the agent completes the cash top-up for me, then my available balance increases by the top-up amount and the top-up appears in my history.
3. Given the simulated card payment fails or the amount is zero or negative, when I attempt a top-up, then my balance is unchanged and I receive a clear error.
4. Given a top-up request is sent to the API, when it succeeds or fails, then a valid top-up returns HTTP 200/201 with the exact EGP amount and a ledger entry, while an invalid or failed top-up returns HTTP 400/422 with no balance change.
US-05: Ledger-based balances
- Linked FR: FR-5 · Priority: Must
Story: As PayLink management, I want every balance change recorded as a ledger entry, with balances computed from the ledger, so that every wallet balance is accurate and every money movement can be traced and proven.
Acceptance criteria
1. Given any balance change (top-up, hold, release, payment, refund), when it is processed, then a ledger entry is created with amount, type, reference and timestamp, and my balance equals the sum of my ledger entries.
2. Given a ledger entry cannot be written, when a balance change is attempted, then the change is not applied and my balance stays the same.
3. Given a transaction was posted wrongly, when it is corrected, then a new reversing entry is added and the original entry is never edited or deleted.
All amounts use exact decimal types, never floating point.
3.2 Biller Catalog
US-06: Add a biller and service
- Linked FR: FR-6
- Priority: Must
Story: As an admin, I want to add a biller and its services to the catalog so that customers can pay new billers and services.
Acceptance criteria
1. Given I am an admin, when I add a biller (e.g. ElectroCo) with a service (e.g. Electricity bills), its required input fields (e.g. meter number), its min and max amounts, and a status of active or disabled, then the biller and service are saved in the catalog with those values.
2. Given I am an admin, when I add a biller or service without its required catalog details, then nothing is saved and I see which details are missing.
3. Given I am not an admin, when I try to add a biller or service, then the request is refused and the catalog is unchanged.
US-07: Edit a biller and service
- Linked FR: FR-6
- Priority: Must
Story: As an admin, I want to edit an existing biller or service so that its input fields and min and max amounts stay correct.
Acceptance criteria
1. Given a biller and service exist in the catalog, when I change a catalog detail (e.g. the min and max amounts for TopUpNet's mobile top-up), then the change is saved and the catalog shows the new values.
2. Given I submit an edit with a required catalog detail removed or invalid, when I save, then the edit is rejected and the previous values stay unchanged.
3. Given I am not an admin, when I try to edit a biller or service, then the request is refused and the catalog is unchanged.
US-08: Disable a biller or service
- Linked FR: FR-6
- Priority: Must
Story: As an admin, I want to disable a biller or service so that customers cannot use it when it should be unavailable.
Acceptance criteria
1. Given a biller or service is active, when I disable it, then its status becomes "disabled" in the catalog.
2. Given a biller or service is disabled, when a customer tries to start a payment for it, then the request is rejected and no payment is created.
3. Given I am not an admin, when I try to disable a biller or service, then the request is refused and its status is unchanged.
US-09: See the list of billers
- Linked FR: FR-7
- Priority: Must
Story: As a customer (basic or verified), I want to see the list of billers and their services so that I can choose what I want to pay.
Acceptance criteria
1. Given I am logged in, when I open the biller list, then I see the billers and services in the catalog (e.g. ElectroCo for electricity bills, AquaCo for water bills, TopUpNet for mobile top-up).
2. Given an admin has added a new biller or service, when I open the list, then I can see it.
3. Given a biller or service is disabled, when I open the list, then it is not shown as available to pay.
US-10: See the input fields a biller requires
- Linked FR: FR-7
- Priority: Must
Story: As a customer (basic or verified), I want to see the input fields each biller requires so that I know what details to enter before paying.
Acceptance criteria
1. Given I select a biller and service, when the details open, then I see the required input fields defined in the catalog (e.g. meter number for ElectroCo, phone number for TopUpNet).
2. Given an admin has edited a biller's input fields, when I open that biller, then I see the updated fields.
3. Given I leave a required input field empty, when I try to continue, then I am told which field is missing and I cannot continue.
3.3 Payment Processing
US-11: Bill inquiry with amount, fee and total
- Linked FR: FR-8
- Priority: Must
Story: As a customer (basic or verified), I want to run a bill inquiry and see the amount, fee and total before paying so that I know exactly what I will be charged.
Acceptance criteria
1. Given I enter my meter number for ElectroCo, when ElectroCo returns a bill of 350.00 EGP, then I see the amount 350.00 EGP, the fee 2.50 EGP and the total 352.50 EGP before I confirm.
2. Given I enter a mobile top-up amount of 50 EGP for TopUpNet, when the fee is calculated, then I see a fee of 1.00 EGP (1.5% is 0.75, the minimum is 1 EGP) and a total of 51.00 EGP.
3. Given a promotion period is active for the chosen biller, when I run an inquiry for that biller, then the fee shown is 0 EGP and the total equals the amount.
4. Given a biller is disabled, when I try to run an inquiry for it, then the inquiry is refused and no amount, fee or total is shown.
US-12: Pay a bill from the wallet
- Linked FR: FR-9
- Priority: Must
Story: As a customer (basic or verified), I want to pay a bill from my wallet so that I can pay quickly without queuing.
Acceptance criteria
1. Given my available balance covers the total of 352.50 EGP and the fraud checks pass, when I confirm the ElectroCo payment, then the payment is sent to ElectroCo with a unique reference. When ElectroCo confirms, the payment becomes Completed, the hold becomes a final charge, and PayLink's fee income is credited.
2. Given my available balance is lower than the total, when I confirm the payment, then the payment becomes Rejected, no money is held and the biller is not called.
3. Given a bill payment request is processed by the API, when it completes or is rejected, then a confirmed payment returns HTTP 200/201 with the EGP total and ledger entry, while insufficient funds returns HTTP 400/422 (or 409 on conflict) with no hold.
US-13: Repeated requests return the original result
- Linked FR: FR-10
- Priority: Must
Story: As a customer (basic or verified), I want a repeated request with the same idempotency key to return the original result so that I am never charged twice for one payment.
Acceptance criteria
1. Given the mobile app sends the same payment twice because the network was slow, when the second request arrives with the same idempotency key, then there is one payment and one charge, and the second request returns the first result. (Hard case #1)
2. Given my original payment is already Completed, when a request with the same key arrives later, then it returns the Completed result and creates no new payment or hold.
3. Given my original payment ended Rejected, when a request with the same key arrives, then it returns the Rejected result and creates no new payment or hold.
4. Given a payment request arrives with a duplicate idempotency key, when handled, then the API returns the original result (HTTP 200/201) without creating a duplicate ledger entry or extra EGP charge.
US-14: Payment life cycle with allowed transitions only
- Linked FR: FR-11
- Priority: Must
Story: As PayLink management, I want every payment to be in exactly one state and to follow only the transitions allowed by the life cycle so that the system stays correct with money and customer funds are never moved in an unexpected way.
Acceptance criteria
1. Given a payment is Initiated, when the fraud checks pass and the wallet has enough funds, then it becomes FundsHeld. When a fraud check fails or funds are insufficient, then it becomes Rejected.
2. Given a payment is FundsHeld, when the request is sent to the biller, then it becomes SentToBiller. Given a payment is SentToBiller, when the biller confirms, then it becomes Completed. When the biller refuses, then it becomes Failed. When there is no answer within the timeout, then it becomes Unknown.
3. Given a payment is Unknown, when the biller later confirms (by callback, retry or settlement file), then it becomes Completed. When the biller later refuses, or reconciliation finds no payment, then it becomes Failed. Given a payment is Failed, when the hold is released to the wallet, then it becomes Refunded.
4. Given a payment is in any state, when a transition that is not in the life cycle is attempted (for example Unknown to Refunded directly, or any change out of Completed, Rejected or Refunded, which are final), then the transition is refused and the payment's state is unchanged.
US-15: Hold funds before calling the biller
- Linked FR: FR-12
- Priority: Must
Story: As a customer (basic or verified), I want my funds to be held before the biller is called so that the money for my payment is secured and cannot be spent twice.
Acceptance criteria
1. Given my payment is Initiated and the fraud checks pass with enough funds, when the payment proceeds, then the total (e.g. 352.50 EGP) moves from my available balance to my held balance and the payment becomes FundsHeld before any request is sent to the biller.
2. Given my payment is FundsHeld, when the request is sent to the biller, then the payment becomes SentToBiller and the money stays held.
3. Given two payments from my wallet arrive at the same moment and the balance covers only one, when both are processed, then one succeeds, the other is Rejected, and my balance never goes negative. (Hard case #4)
US-16: Release held funds if the payment fails
- Linked FR: FR-12
- Priority: Must
Story: As a customer (basic or verified), I want the held funds to be released if my payment fails so that I am never charged for a payment the biller never received.
Acceptance criteria
1. Given AquaCo refuses a payment with an error code, when the refusal is received, then the payment becomes Failed, the hold is released to my wallet, the payment becomes Refunded, and I get an SMS with a clear reason. (Hard case #3)
2. Given a payment is Failed, when the hold is released, then my available balance increases by the full held amount.
3. Given a payment is Unknown, when time passes with no confirmation or refusal, then the hold is not released automatically.
US-17: A timeout makes the payment Unknown
- Linked FR: FR-13
- Priority: Must
Story: As a customer (basic or verified), I want a payment that times out to become Unknown, with my money kept safe so that I am neither charged twice nor refunded while the biller may have received it.
Acceptance criteria
1. Given ElectroCo takes 12 seconds to answer, when the 10-second timeout for live billers passes, then the payment becomes Unknown, I am told it is being processed, and my money stays held. (Hard case #2)
2. Given a payment is Unknown, when I view it, then it is not shown as Failed or Refunded.
US-18: Re-query Unknown payments by the retry rules
- Linked FR: FR-13
- Priority: Must
Story: As a customer (basic or verified), I want an Unknown payment to be re-queried by the retry rules so that it is resolved correctly without me paying again.
Acceptance criteria
1. Given a payment is Unknown, when the retry rules run, then the biller is re-queried up to 3 times, after 1, 5 and 15 minutes.
2. Given a payment is Unknown, when a re-query shows the biller confirms the payment, then the payment becomes Completed.
3. Given a payment is Unknown, when a re-query shows the biller refuses the payment, then the payment becomes Failed.
4. Given a payment is Unknown and all 3 re-queries have been made, when the biller has still not confirmed or refused, then the payment stays Unknown, waits for reconciliation, and my money stays held (it is not refunded automatically).
US-19: Reject payments outside the single-payment limits
- Linked FR: FR-18
- Priority: Must
Story: As a customer (basic or verified), I want a payment outside the single-payment limits to be rejected with a clear reason so that I understand what to change.
Acceptance criteria
1. Given I try to pay more than 10,000 EGP in one payment, when I submit it, then it is rejected with a reason stating that the maximum single payment is 10,000 EGP.
2. Given I try to pay less than 5 EGP in one payment, when I submit it, then it is rejected with a reason stating that the minimum single payment is 5 EGP.
3. Given a payment is rejected for its amount, when I check my wallet, then no money is held and the biller is not called.
US-20: Reject payments above the daily limit
- Linked FR: FR-18
- Priority: Must
Story: As a customer (basic or verified), I want a payment above my daily limit to be rejected with a clear reason so that I know my limit and how to raise it.
Acceptance criteria
1. Given I am a basic customer and this payment would take my payments today above 5,000 EGP, when I submit it, then the payment becomes Rejected, no money is held, and the reason states the daily limit of 5,000 EGP.
2. Given I am a verified customer and this payment would take my payments today above 30,000 EGP, when I submit it, then the payment becomes Rejected, no money is held, and the reason states the daily limit of 30,000 EGP.
3. Given I was upgraded to verified, when I submit a payment that is above 5,000 EGP for the day but within 30,000 EGP, then the limit check does not reject it.
3.4 Biller Integration
US-21: Accept TopUpNet's asynchronous callbacks
- Linked FR: FR-14
- Priority: Must
Story: As the biller TopUpNet, I want PayLink to accept my asynchronous callbacks with "success" or "failed" so that the final result of each mobile top-up is recorded correctly and I am paid correctly.
Acceptance criteria
1. Given a customer submits a mobile top-up, when PayLink sends it to TopUpNet and TopUpNet replies "accepted", then the payment is not yet Completed and the customer's money stays held until the callback arrives.
2. Given TopUpNet replied "accepted", when TopUpNet calls PayLink's callback URL with "success", then the payment becomes Completed and the hold becomes a final charge.
3. Given TopUpNet replied "accepted", when TopUpNet calls the callback URL with "failed", then the payment becomes Failed, the hold is released to the customer's wallet, and the payment becomes Refunded.
US-22: Ignore duplicate callbacks
- Linked FR: FR-14
- Priority: Must
Story: As a customer (basic or verified), I want duplicate callbacks from TopUpNet to be ignored so that I am never charged twice for one top-up.
Acceptance criteria
1. Given TopUpNet calls the callback twice with "success" for the same payment, when the second callback arrives, then the payment completes once and the second callback is ignored and logged. (Hard case #6)
2. Given a payment is already Completed, when a duplicate callback arrives, then my balance and ledger are unchanged, with no second charge and no second fee or commission credit.
3. Given a payment is already Failed, when a duplicate "failed" callback arrives, then the payment state is unchanged, the hold is not released a second time, and the duplicate is ignored and logged.
US-23: Pay electricity bills through ElectroCo
- Linked FR: FR-15
- Priority: Must
Story: As a customer (basic or verified), I want to pay electricity bills through ElectroCo so that I can pay my bill quickly from my wallet.
Acceptance criteria
1. Given I enter my meter number, when PayLink sends the inquiry to ElectroCo (REST, JSON), then ElectroCo answers in under 1 second and I see the bill.
2. Given I confirm a payment, when ElectroCo confirms immediately, then the payment becomes Completed.
3. Given a payment was sent to ElectroCo, when ElectroCo gives no answer within the 10-second timeout, then the payment becomes Unknown and my money stays held. (Hard case #2)
US-24: Pay water bills through AquaCo
- Linked FR: FR-15
- Priority: Must
Story: As a customer (basic or verified), I want to pay water bills through AquaCo so that I can pay them from my wallet the same way as any other bill, whatever format AquaCo uses.
Acceptance criteria
1. Given I pay a water bill, when PayLink sends the request to AquaCo (SOAP-style XML over HTTP) and AquaCo answers in 2 to 4 seconds, then the payment becomes Completed or Failed according to AquaCo's answer, and not Unknown.
2. Given AquaCo answers with its own field names and error codes, when PayLink processes the answer, then I see the same result and message format as for any other biller.
3. Given I try to pay more than the bill amount, when AquaCo rejects the payment, then the payment becomes Failed and the hold is released to my wallet.
US-25: One adapter per biller
- Linked FR: FR-15
- Priority: Must
Story: As PayLink management, I want one adapter per biller that hides the biller's protocol and handles timeout, retry and callbacks so that the system is easy to extend with new billers without touching existing modules.
Acceptance criteria
1. Given a new biller must be added, when the team adds it, then only a new integration (adapter) and configuration are added, and existing modules are unchanged. (Hard case #8)
2. Given ElectroCo (REST, JSON), AquaCo (SOAP-style XML over HTTP) and TopUpNet (REST, JSON, asynchronous), when the payment module requests an inquiry or a payment, then it gets the result through the biller's adapter without knowing the biller's protocol or format.
3. Given a live biller does not answer within 10 seconds, when the adapter reports the timeout, then the payment becomes Unknown and is re-queried by the retry rules.
US-26 (optional): Pay internet bills through NetCo by daily batch
- Linked FR: FR-15 (NetCo is optional)
- Priority: Could
Story: As a customer (basic or verified), I want to pay internet bills through NetCo so that my internet payment reaches NetCo even though it only accepts a daily batch file.
Acceptance criteria
1. Given NetCo is supported, when the daily batch runs, then PayLink uploads one CSV file with that day's payments to NetCo.
2. Given PayLink has uploaded a payment file, when the result file arrives the next morning, then PayLink updates each listed payment to Completed or Failed.
3. Given NetCo has no live inquiry, when I select NetCo, then no live inquiry is sent to NetCo.
3.5 Fees and Commissions
US-27: Fixed fee for electricity and water
- Linked FR: FR-16
- Priority: Must
Story: As a customer (basic or verified), I want to be charged a fixed fee of 2.50 EGP for electricity and water bills so that I know the exact fee and total before paying.
Acceptance criteria
1. Given my ElectroCo bill is 350.00 EGP, when I run the inquiry, then the fee is 2.50 EGP and the total is 350.00 + 2.50 = 352.50 EGP.
2. Given my AquaCo bill is 120.00 EGP, when I run the inquiry, then the fee is 2.50 EGP and the total is 120.00 + 2.50 = 122.50 EGP.
3. Given my AquaCo bill is 1,000.00 EGP, when I run the inquiry, then the fee is still 2.50 EGP (it does not change with the amount) and the total is 1,000.00 + 2.50 = 1,002.50 EGP.
4. Given I pay the 120.00 EGP water bill (total 122.50 EGP held), when AquaCo refuses the payment, then the payment becomes Failed, all 122.50 EGP is released to my wallet, and no fee income is credited to PayLink.
US-28: Percentage fee for mobile top-up
- Linked FR: FR-16
- Priority: Must
Story: As a customer (basic or verified), I want the mobile top-up fee to be 1.5% of the amount, with a minimum of 1 EGP so that I know the exact fee and total before paying.
Acceptance criteria
1. Given I top up 100.00 EGP, when the fee is calculated, then the fee is 100.00 × 1.5% = 1.50 EGP and the total is 101.50 EGP.
2. Given I top up 50.00 EGP, when the fee is calculated, then 50.00 × 1.5% = 0.75 EGP is below the minimum, so the fee is 1.00 EGP and the total is 51.00 EGP.
3. Given I top up 5.00 EGP (the minimum single payment), when the fee is calculated, then 5.00 × 1.5% = 0.075 EGP is below the minimum, so the fee is 1.00 EGP and the total is 6.00 EGP.
4. Given I pay a 100.00 EGP top-up (total 101.50 EGP held), when TopUpNet calls back with "failed", then all 101.50 EGP is released to my wallet and no fee income is credited.
US-29: Tiered fee for internet bills
- Linked FR: FR-16
- Priority: Must
Story: As a customer (basic or verified), I want the internet bill fee to be 2 EGP up to 200 EGP and 4 EGP above so that I know the exact fee and total before paying.
Acceptance criteria
1. Given my internet bill is 150.00 EGP, when the fee is calculated, then the fee is 2.00 EGP and the total is 152.00 EGP.
2. Given my internet bill is exactly 200.00 EGP, when the fee is calculated, then the fee is 2.00 EGP (the "up to 200" tier) and the total is 202.00 EGP.
3. Given my internet bill is 200.01 EGP, when the fee is calculated, then the fee is 4.00 EGP (the "above 200" tier) and the total is 204.01 EGP.
4. Given I pay a 250.00 EGP internet bill (total 254.00 EGP held), when the result file shows the payment failed, then all 254.00 EGP is released to my wallet and no fee income is credited.
US-30: Promotion period with zero fee
- Linked FR: FR-16
- Priority: Must
Story: As a customer (basic or verified), I want to pay no fee for the chosen biller during a promotion period so that I save money while the promotion runs.
Acceptance criteria
1. Given a promotion for ElectroCo is configured with start and end dates that include today, when I pay a 350.00 EGP electricity bill, then the fee is 0.00 EGP and the total is 350.00 EGP (instead of 352.50 EGP).
2. Given the promotion for ElectroCo has ended, when I pay the same 350.00 EGP bill, then the normal fee of 2.50 EGP applies and the total is 352.50 EGP.
3. Given the promotion is configured for ElectroCo only, when I pay a 120.00 EGP AquaCo water bill during the period, then the normal fee of 2.50 EGP applies and the total is 122.50 EGP.
US-31: Agent pays on behalf of a customer
- Linked FR: FR-17
- Priority: Should
Story: As an agent, I want to pay a bill on behalf of a customer so that customers without the app can pay at my shop and I can earn commission.
Acceptance criteria
1. Given a customer asks me to pay their 350.00 EGP ElectroCo bill, when I submit the payment, then the payment follows the same life cycle as any other payment, with a fee of 2.50 EGP and a total of 352.50 EGP.
2. Given I submit a payment on behalf of a customer, when the biller refuses it, then the payment becomes Failed and I earn no commission.
US-32: Agent commission credited on completion
- Linked FR: FR-17
- Priority: Should
Story: As an agent, I want to earn 40% of the service fee, credited to my wallet when the payment completes so that I am paid correctly for the payments I make.
Acceptance criteria
1. Given I pay a 350.00 EGP electricity bill (fee 2.50 EGP) for a customer, when the payment completes, then 2.50 × 40% = 1.00 EGP is credited to my wallet with a ledger entry.
2. Given I pay a 100.00 EGP mobile top-up (fee 1.50 EGP), when the payment completes, then 1.50 × 40% = 0.60 EGP is credited to my wallet.
3. Given I pay a 5.00 EGP mobile top-up (fee 1.00 EGP, the minimum), when the payment completes, then 1.00 × 40% = 0.40 EGP is credited to my wallet.
4. Given a payment I made is Failed, Rejected or Unknown, when I check my wallet, then no commission has been credited. It is credited only when the payment becomes Completed.
3.6 Notifications
US-33: Message on payment completion
- Linked FR: FR-22
- Priority: Must
Story: As a customer (basic or verified), I want to receive an SMS and a push message when my payment completes so that I have a receipt and know the biller received my money.
Acceptance criteria
1. Given the biller confirms my 350.00 EGP ElectroCo payment (total 352.50 EGP), when the payment becomes Completed, then I receive one SMS and one push message about the completion.
2. Given my payment was Unknown and the biller later confirms it, when the payment becomes Completed, then I receive the SMS and push message at that point.
3. Given the push message cannot be delivered, when my payment completes, then the payment stays Completed and my balance is unchanged.
US-34: Message on payment failure
- Linked FR: FR-22
- Priority: Must
Story: As a customer (basic or verified), I want to receive an SMS and a push message when my payment fails so that I know I was not charged and why the payment failed.
Acceptance criteria
1. Given AquaCo refuses my payment with an error code, when the payment becomes Failed and the hold is released, then I receive an SMS and a push message with a clear reason. (Hard case #3)
2. Given my payment becomes Failed after being Unknown (the biller later refuses, or reconciliation finds no payment), when the state changes, then I receive the SMS and push message.
3. Given the push message cannot be delivered, when my payment fails, then the payment stays Failed and my released funds are unchanged.
US-35: Retry failed notifications
- Linked FR: FR-23
- Priority: Should
Story: As a customer (basic or verified), I want a failed notification to be retried 3 times so that a temporary problem does not stop me from getting my receipt.
Acceptance criteria
1. Given the SMS for my completed payment fails to send, when the failure is detected, then PayLink retries the SMS up to 3 times.
2. Given the first retry succeeds, when the SMS is delivered, then no further retries are made.
3. Given the 3rd retry also fails, when the failure is detected, then no 4th retry is made.
US-36: Mark notifications undelivered without affecting the payment
- Linked FR: FR-23
- Priority: Should
Story: As PayLink management, I want a notification that still fails after 3 retries to be marked undelivered so that notification problems never affect payments or money.
Acceptance criteria
1. Given the SMS provider is down when a payment completes, when the SMS fails, then the payment still completes, the SMS is retried, and it is finally marked undelivered. (Hard case #5)
2. Given an SMS has failed 3 retries, when the last retry fails, then the notification is marked undelivered.
3. Given a notification is marked undelivered, when I check the payment, then its state, the customer's balance and the ledger are unchanged.
3.7 Fraud Checks
US-37: Velocity rule threshold
- Linked FR: FR-19
- Priority: Should
Story: As PayLink management, I want an account that makes more than 5 payments in 60 seconds to be blocked for 10 minutes so that rapid repeated payments from one account are stopped.
Acceptance criteria
1. Given an account makes payments at 10:00:00, 10:00:10, 10:00:20, 10:00:30 and 10:00:40 (5 in 60 seconds), when the 5th payment is submitted, then the velocity rule does not block it and the account is not blocked.
2. Given the same account submits a 6th payment at 10:00:50 (6 within 60 seconds), when the fraud checks run, then the account is blocked for 10 minutes, until 10:10:50, and the payment is Rejected.
3. Given an account makes 5 payments, when the 6th payment is submitted at 10:01:15, more than 60 seconds after the 1st, then the velocity rule does not block it.
US-38: Velocity block lasts 10 minutes
- Linked FR: FR-19
- Priority: Should
Story: As a customer (basic or verified), I want the velocity block to last 10 minutes and then end so that I can pay again without contacting anyone.
Acceptance criteria
1. Given my account was blocked by the velocity rule at 10:00:50, when I submit a payment at 10:05:00, then the payment is Rejected, no money is held and the biller is not called.
2. Given my account was blocked by the velocity rule at 10:00:50, when I submit a payment at 10:11:00 (more than 10 minutes later), then the blocked-account check no longer rejects it and the payment is processed normally.
US-39: Block an account
- Linked FR: FR-21
- Priority: Should
Story: As a support employee, I want to block an account so that I can stop payments from an account when I handle a customer problem.
Acceptance criteria
1. Given an account is not blocked, when I block it, then the account is marked blocked.
2. Given an account is blocked by me, when its owner submits a payment, then the payment is Rejected, no money is held and the biller is not called.

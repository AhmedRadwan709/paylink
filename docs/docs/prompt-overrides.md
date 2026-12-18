# Override: Payment Process Biller Invocation

## Prompt Given to AI
> "Update app/payments/processor.py so that the payment workflow actively invokes the biller adapter to process the payment, instead of executing a direct wallet charge without contacting the biller."

## Human Intervention & Rationale
* **Identified Issue:** The AI-generated flow was halting at the wallet level without calling the integrated biller adapter contracts.
* **Action Taken:** Overrode the AI assumption to enforce that `PaymentService` transitions through `SentToBiller`, calling `BillerAdapter` to handle external settlement.

## Verdict
* **Status:** Fixed and Locked
* **Impact:** Aligns the processor with the required contract and prevents breaking hard cases.

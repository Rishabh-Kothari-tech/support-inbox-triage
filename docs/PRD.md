# Product requirements: support inbox triage for the bank

One page. Each section follows a letter of TRIAGE, the framework to think from the brief (our construction). All rupee figures and the bank are invented for teaching.

| Owner | Reviewed by | Version and date | Pull request |
|---|---|---|---|
| <Product and Field Owner> | <two teammates> | v1, Mon 7 Dec | <#n> |

## T: Task. The problem in the client's money

About 40,000 messages a week reach the bank's inbox. If a person read every message, it would cost Rs 12 each, or Rs 12,000 per 1,000. The bank's keyword router automates 71.3% of validation messages, but misroutes 23.3% of those and lets 45 of 119 fraud messages wait in a non-fraud queue. That works out to Rs 66,518 per 1,000 (`results/val/keyword.json`), more than reading everything by hand. For every message, our system decides one of seven queues, or HUMAN with a confidence, so that the bank pays less than Rs 12,000 per 1,000 and no fraud message waits in the wrong queue.

**Users and their journey.** The people involved:
- the customer, who writes the message;
- the triage system (ours);
- the triage agent, who reads HUMAN messages for Rs 12 each;
- the queue agents, who re-route a misroute for Rs 40;
- the fraud desk, which freezes cards within minutes;
- the operations lead, who owns the intent-to-queue map.

```mermaid
flowchart LR
  A[Customer message arrives] --> B{Empty, nonsense or out of scope?}
  B -- yes --> H[HUMAN: triage agent reads and routes, Rs 12]
  B -- no --> C{Top queue probability above the threshold?}
  C -- no --> H
  C -- yes --> D{Any fraud signal and top queue is not FRAUD?}
  D -- yes --> H
  D -- no --> E[Auto-route to queue]
  E --> F{Right queue?}
  F -- yes --> G[Resolved by queue agent]
  F -- no --> R[Agent re-routes by hand, Rs 40; plus Rs 2,000 if it was fraud]
```

## R: Risk. What each wrong call costs

| Wrong call | Who is hurt, and how | Cost in the client's model | Cost the model leaves out |
|---|---|---|---|
| A fraud message routed to a non-fraud queue | The customer: the card stays live while money can still leave. The bank absorbs losses. | Rs 40 plus Rs 2,000 | Fraud losses beyond Rs 2,000, regulator complaints, lost trust |
| A misroute between two ordinary queues | The customer waits longer, and a queue agent spends time re-routing | Rs 40 | Repeat contacts from the customer, and the customer's frustration |
| An out-of-scope message auto-routed | A queue agent reads something they cannot act on | Rs 40 (counts as a misroute) | The customer's real question goes unanswered |
| A clear banking message handed to a person | Nobody is harmed, but a person's time is spent | Rs 12 | A slower first response at peak hours |

## I: Inputs. What we have and what we lack

- Banking77 (10,003 training messages, 77 intents, CC BY 4.0) mapped to 7 queues by the bank's operations lead, plus CLINC150 out-of-scope messages (CC BY 3.0). The bank's own history is unusable, because its labels came from the keyword router.
- Biggest weakness for an Indian bank: zero training rows mention UPI, rupees, KYC, Aadhaar, NEFT, IMPS or OTP. The text is UK flavoured (GBP 66 rows, UK 61). See `docs/DATA_AUDIT.md`, section 7.
- Field sample B (40 messages from people outside the team, Indian context welcome) tests exactly that gap, against the client's third claim.

## Scope and non-goals

- In scope: one queue or HUMAN per English (or lightly code-mixed) text message, with a confidence; a predict command; a proof table against the five terms.
- Not in scope this week: replying to customers; reading attachments, images or voice; full Hindi or other regional-language support; changing the official intent map (change requests only); real-time integration with Freshdesk.

## Success measures linked to the client terms

| Client term | How we measure it | Our target on validation, with margin | Evidence file |
|---|---|---|---|
| Fraud messages auto-routed to a wrong queue | `client/accept.py score` | 0 of 119 (limit scales to 1 of 119) | `results/val/<system>.json` |
| Out-of-scope messages auto-routed | `client/accept.py score` | at most 5 of 100 (limit 10) | `results/val/<system>.json` |
| Misroutes among auto-routed messages | `client/accept.py score` | at most 2.0% (limit 3%) | `results/val/<system>.json` |
| Messages auto-routed | `client/accept.py score` | at least 75% (limit 70%) | `results/val/<system>.json` |
| Cost per 1,000 messages | `client/accept.py score` | below Rs 9,000 (limit Rs 12,000) | `results/val/<system>.json` |

Our validation targets are stricter than the client's limits because we choose the threshold on validation. Validation numbers are therefore optimistic, and the frozen test and the field samples use other writers' wording.

## A: Alternatives. Eliminated one at a time, with a number

| Option | What it is | Evidence for | Evidence against | The deciding number | Verdict and date |
|---|---|---|---|---|---|
| Send everything to a person | Today's manual process | Passes all three safety terms | 0% auto-routed | Rs 12,000 per 1,000, fails cost and automation | Eliminated, Mon 7 Dec (brief p. 7) |
| Keyword router (the bank's) | `client/keyword_rules.csv` | 71.3% auto-routed, 2 of 100 OOS | 45 of 119 fraud missed, 23.3% misroutes | Rs 66,518 per 1,000 (`results/val/keyword.json`) | Eliminated as a final system; kept as reference, Mon 7 Dec |
| TF-IDF plus logistic regression with a threshold | Classical baseline | Fast, explainable, probabilities to threshold | Unknown until Tue | `results/val/baseline.json` | Open, Tue 8 Dec |
| PyTorch mean-of-embeddings model with its own threshold | Neural model | Learns word vectors | Needs more care: loss curves, stopping rule | `results/val/neural.json` | Open, Wed 9 Dec |

## G: Guardrails. When the system refuses and hands over

1. Empty input, or input with no letters, goes to HUMAN. Tested with `predict ""` and `predict "?!?"` (demo step D3, requirement R7).
2. The top queue probability is below the operating-point threshold, chosen on validation per model: HUMAN. Tested by the validation sweep.
3. The message contains a fraud signal (the bank's FRAUD keyword rule: stolen, fraud, don't recognise, unauthorised, hacked, lost my card or phone, compromised) but the model's top queue is not FRAUD: HUMAN, never another queue. Tested on the FRAUD rows of validation.
4. Out-of-scope messages are caught by guardrail 2 at the threshold. Tested on the 100 OOS rows in validation (target at most 5 auto-routed).

## E: Evidence that would change the decision

Kill criteria, written before any model result:
- Any system with more than 1 of 119 validation fraud messages auto-routed to a wrong queue at its chosen threshold does not ship.
- If no threshold gives both at most 3% misroutes and at least 70% auto-routed on validation, we tell the bank the terms cannot be met together, rather than ship.
- If field sample B's misroute rate among auto-routed messages is more than double the validation rate, we report that the client's third claim fails, and recommend a lower automation share for Indian wording.

First claim to test: claim 1, "one message in five lands in the wrong queue". It is settled by the keyword router's misroute rate on validation: 23.3%, which roughly supports it (DEC-003).

## Risks to the project this week

| Risk | Likelihood | Impact | Mitigation | Owner |
|---|---|---|---|---|
| Fraud term cannot be met at 70% automation | Medium | High | Fraud-signal guardrail; per-model threshold sweep | <Baseline Owner> |
| Field sample B collected late | Medium | Medium | Each member asks 10 people on Monday night | <Product and Field Owner> |
| Frozen test used for tuning by accident | Low | High | Only `accept.py test` touches it, and every run is logged | <Data Owner> |
| One person commits most of the work | Medium | High (individual marks) | Every change goes through a reviewed PR from its owner's account | All |

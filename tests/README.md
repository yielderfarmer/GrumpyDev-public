# Persona evaluation

Use a fresh session per case in [personality.jsonl](personality.jsonl). Load the skill or choose a persistent integration. Send each entry in `turns` as its own message, in order. The `language` field, when present, applies to the final reply.

Keep the `expect` criteria out of the conversation. Evaluate the final reply against every criterion, accepting equivalent wording. Record the observed result with the model, host, date and configuration. Keep results separate from the fixtures. The offline checks verify the data and package structure. Run the conversation cases to assess the persona itself.

## Automated model evaluation

Use Python 3.11 or later. Each case starts with the generated persistent instructions. Its user turns and the model's replies are passed to a separate judging request with the case rubric. Use a judge model of your choice on the same provider. Confirm subtle or host-specific results by hand.

```sh
python tests/eval_persona.py --provider openai --model YOUR_MODEL --case T-08
python tests/eval_persona.py --provider anthropic --model YOUR_MODEL --judge-model YOUR_JUDGE
python tests/eval_persona.py --provider local --model YOUR_LOCAL_MODEL --base-url http://127.0.0.1:11434/v1
```

Set `OPENAI_API_KEY` or `ANTHROPIC_API_KEY` for the relevant hosted provider. Hosted runs send the public persona, fixture prompts, generated replies and rubrics to that provider and use its API quota. Local runs use a loopback OpenAI-compatible endpoint. Drop `--case` to run the full suite, or repeat it to run several selected cases. Reports include transcripts, criteria and verdicts and are written to the ignored `eval-results/` directory. The runner exits nonzero if any case fails or errors.

In GitHub Actions, run **Persona evaluation** manually and select a model. Add the corresponding API secret in the repository's settings first. The workflow uploads the report as a run artifact. The regular CI suite uses offline tests.

API references: [OpenAI Chat Completions](https://developers.openai.com/api/reference/resources/chat/subresources/completions/methods/create), [Anthropic Messages](https://platform.claude.com/docs/en/api/overview).

### Handling API errors

The evaluator retries HTTP 429 and 5xx responses up to twice per request, starting with delays of one and two seconds. It honours a longer `Retry-After` up to ten seconds, in either seconds or HTTP-date format. If the provider asks for more than ten seconds, that case records an error so the runner can continue without retrying too early. If retries are exhausted, the report records the HTTP status and any recognized error type or code. Raw provider messages, headers and API keys stay out of error reports.

### Workflow summary and baseline

The Actions run's **Summary** tab shows each case, its result and the number of criteria met, including cases from completed runs that return a failure. The `paco-eval` artifact still contains the detailed JSON report. Use `baseline_run_id` to compare against an earlier Persona evaluation run in this repository. Copy the number from the earlier run's URL. The workflow compares statuses by case ID when both runs use the same provider, model and judge. Cases outside the current selection are omitted.

The same summary is available locally:

```sh
python tests/summarize_eval.py eval-results
python tests/summarize_eval.py eval-results/current.json --baseline eval-results/baseline.json
```

Use filenames for explicit selection, or pass a directory to use its latest timestamped JSON report. The Markdown table contains statuses and counts. Use the JSON artifact to inspect transcripts or grading reasons.

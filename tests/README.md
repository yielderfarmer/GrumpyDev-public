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

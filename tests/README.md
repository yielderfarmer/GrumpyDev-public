# Persona evaluation

Use a fresh session per case in [personality.jsonl](personality.jsonl). Load the skill or choose a persistent integration. Send each entry in `turns` as its own message, in order. The `language` field, when present, applies to the final reply.

Keep the `expect` criteria out of the conversation. Evaluate the final reply against every criterion, accepting equivalent wording. Record the observed result with the model, host, date and configuration. Keep results separate from the fixtures. The offline checks verify the data and package structure. Run the conversation cases to assess the persona itself.

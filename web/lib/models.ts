const EMBED_HINTS = ["embed", "bge", "m3", "e5-", "gte", "minilm"];

/**
 * Ollama does not mark a model as "embedding" or "chat", so the name is the only
 * signal. Anything that looks like an encoder goes in the embedding picker; the
 * rest goes in the language picker. The configured embedding model is always
 * offered, even when it is not installed yet.
 */
export function splitModels(
  models: string[],
  currentEmbed: string,
): { llm: string[]; embed: string[] } {
  const embed = models.filter((m) => EMBED_HINTS.some((hint) => m.toLowerCase().includes(hint)));
  const llm = models.filter((m) => !embed.includes(m));
  if (!embed.includes(currentEmbed)) embed.unshift(currentEmbed);
  return { llm: llm.length ? llm : [currentEmbed], embed };
}

/** A thinking build burns most of the budget on <think> and can answer empty. */
export function isThinkingModel(model: string): boolean {
  return model.toLowerCase().includes("qwen3") && !model.toLowerCase().includes("instruct");
}

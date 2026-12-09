# faithcheck-ai

Screen LLM outputs for ungrounded claims. Three checkers in one package: a scorer based NLI faithfulness check, a self consistency check, and an API based LLM judge check.

![faithcheck-ai demo](https://raw.githubusercontent.com/pchi1606/faithcheck-ai/main/docs/images/faithcheck-ai-demo.png)

- GitHub: https://github.com/pchi1606/faithcheck-ai
- Demo: https://faithcheck-ai-demo-hfvfgdsuhrgfjdabniwjrq.streamlit.app/
- PyPI: https://pypi.org/project/faithcheck-ai/

## What it does

The faithfulness checker splits a generated answer into sentence level claims and scores each one against the retrieved context with natural language inference (NLI). A claim is supported when entailment is at least 0.6, refuted when contradiction is at least 0.6 and greater than entailment, and uncertain otherwise.

Each claim is scored against every passage. The verdict comes from the passage that supports the claim best. The faithfulness score is the share of claims judged supported. An answer with no claims gets a score of None, not 0.0.

The self consistency checker calls a generator function you supply n times (default 5) and measures agreement as the average entailment score across every pair of sampled answers. Agreement does not prove correctness: the samples can agree and all be wrong. The score describes the whole set of samples, not one sample.

The judge checker sends the context, the query, and the answer sentence level claims to an LLM judge (the Gemini API, on a locked configuration) and collects a verdict for each claim, with a one line reason for every claim judged unsupported. This path uses the network and a Gemini API key. It does not run on your machine.

One caution up front. On the RAGTruth benchmark, whose contexts are long, the default scorer based pipeline flagged most faithful responses: 69 of 75 faithful responses in one run and 71 of 75 in the other. The long contexts are the cause: each claim's entailment score sits near zero against them, so most claims are marked uncertain and the response is flagged. Performance on short passages has not been measured.

The tests use a fixed stub scorer and a stub network layer. They never call a live model or API. In the base environment the suite reports 39 passed and 2 skipped; with the optional framework packages installed it reports 41 passed.

## Main features

- Sentence level NLI faithfulness check that follows the claim splitting idea of FActScore and the RAGAS faithfulness metric
- Self consistency agreement score over sampled answers, inspired by SelfCheckGPT
- API based LLM judge checker on a locked configuration (model gemini-3.5-flash, temperature 0, rubric v1), with a record of the settings used in every result
- Per claim audit record: verdict, entailment and contradiction scores, and the passage each verdict rests on
- Base install with no declared third party dependencies; bring your own scorer, or add the NLI extra
- Integrations for LangChain and LangSmith, and for LlamaIndex
- Command line tool for faithfulness checking in both modes

## Installation

```bash
pip install "faithcheck-ai[nli]"          # standard: includes the NLI backend
pip install faithcheck-ai                 # minimal base: no declared third party dependencies, bring your own scorer
pip install "faithcheck-ai[llamaindex]"   # optional: LlamaIndex integration
pip install "faithcheck-ai[langchain]"    # optional: LangSmith custom evaluator integration
```

Requires Python 3.9 or later. The validation suite was run on Python 3.12.3.

## Usage

The first examples use the default NLI backend and need the standard [nli] install. With the minimal base install, pass your own scorer.

```python
from faithcheckai import check_faithfulness

report = check_faithfulness(
    answer="The Eiffel Tower is in Paris. It was designed by Da Vinci.",
    contexts=["The Eiffel Tower stands in Paris and opened in 1889."],
)
print(report.summary())
```

Output with the default model. Scores vary with other models:

```
Faithfulness: 50% (1/2 claims supported)
Mean entailment: 0.50
  [+] supported (ent=1.00) The Eiffel Tower is in Paris.
  [?] uncertain (ent=0.00) It was designed by Da Vinci.
```

Self consistency:

```python
from faithcheckai import self_consistency

# generate_fn is any callable with no arguments returning one sampled answer;
# close over your own model client and prompt (llm/prompt are yours):
report = self_consistency(lambda: llm(prompt, temperature=0.7), n=5)
print(report.score)  # agreement score, 0.0 to 1.0 (None if n < 2: no pairs compared)
```

The judge path (needs a Gemini API key in the environment; every call uses the network):

```python
from faithcheckai.judge import check_with_judge

report = check_with_judge(
    answer="The Eiffel Tower is in Paris. It was designed by Da Vinci.",
    context="The Eiffel Tower stands in Paris and opened in 1889.",
    query="Where is the Eiffel Tower?",
)
print(report.summary())
```

## Links

- GitHub: https://github.com/pchi1606/faithcheck-ai
- Demo: https://faithcheck-ai-demo-hfvfgdsuhrgfjdabniwjrq.streamlit.app/
- PyPI: https://pypi.org/project/faithcheck-ai/

## License

MIT. See LICENSE. The default NLI model, cross-encoder/nli-deberta-v3-small, is a separate artifact under the Apache License 2.0; any other model you plug in carries its own license.

## Releasing

Releases are published straight from GitHub using PyPI trusted publishing. Each release carries provenance attestations that link the published files back to the source and the build. The latest release was published this way.

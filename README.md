<p align="center">
  <img src="assets/repo-logo.svg" alt="llm-based-doc-summarizer-20241130-1300 logo" width="100%">
</p>

# LLM-based Document Summarizer

A MATLAB Live Script that downloads an HTML document, extracts plain text, splits
the text into sentence-based chunks, calls a Hugging Face summarization model for
each chunk, and joins the resulting summaries.

> 📊 **Docs & visual dashboard:** [docs/README.md](docs/README.md) — 설정·모델 대시보드, 파이프라인, 오류 처리 가드, 저장소 구성 SVG 4장과 문서 정리.

![Overall flow of Document Summarizer](entire-flow.jpg)

## Requirements

- MATLAB R2024b (the version used to save the Live Script); earlier releases
  have not been tested here.
- Text Analytics Toolbox: `extractHTMLText`, `tokenizedDocument`,
  `splitSentences`, `joinWords` and `doclength`.
- An internet connection, and a Hugging Face access token authorized for
  Inference Providers. Requests may be subject to billing and rate limits.

## Getting started

1. Clone or download this repository and make it the MATLAB current folder.
2. Create a token at [Hugging Face settings](https://huggingface.co/settings/tokens)
   with the permissions required by the inference service. Save it as the first
   line of `API_KEY.txt` in the MATLAB current folder. The file is git-ignored.
   Do not commit it or print the token in Live Editor output.
3. Open `malab-doc-summarizer-hf-api.mlx` (the original filename).
4. Set the document URL in section 1, for example:

   ```matlab
   url = "https://www.gutenberg.org/files/11/11-h/11-h.htm";
   ```

   A sample arXiv HTML document is also provided in a comment. Use a URL for an
   HTML page, not a PDF file. Only submit document text you are authorized to
   share with the inference provider.
5. Set `chunkSize` in section 2 (default: 300). It is an approximate number of
   MATLAB word tokens, not a model-specific tokenizer limit.
6. Run the Live Script. It displays the extracted text, its length, chunk
   count, progress and the combined summary in lines up to 80 characters.

### Token security

If a token was ever committed or shown in Live Editor output, revoke it and
generate a new token. Removing a token from the current branch does not remove
it from repository history or previously downloaded copies. Clear saved
Live Editor output before distributing a notebook. The historical demo GIF was removed from the current branch because its recorded screen displayed a token. The script validates that
the first line of `API_KEY.txt` is non-empty and no longer prints the token.

## Model and endpoints

The request in `summarizeTextHuggingFace` uses the Hugging Face HF Inference router
and JSON payloads with an `inputs` field:

```matlab
url = "https://router.huggingface.co/hf-inference/models/facebook/bart-large-cnn";
```

The example model is the one illustrated in the
[Hugging Face summarization API guide](https://huggingface.co/docs/inference-providers/en/tasks/summarization).
To change models, select a model actually served by HF Inference for
summarization, and adapt the URL in the helper. A model card alone does not
guarantee that the hosted model is available. See [models/README.md](models/README.md)
for historical model examples. The previous `google/pegasus-xsum` model is
described in [models/pegasus-xsum-model.md](models/pegasus-xsum-model.md).
The endpoint and model availability were not tested against the live service
as part of offline validation.

## Processing and error behavior

- `createChunks(text, chunkSize)` groups tokenized sentences up to the specified
  approximate token budget. It excludes empty chunks and stops if a single
  sentence exceeds the budget; split that sentence or adjust the limit within
  the model's actual input budget.
- If no text is extracted, the script stops rather than sending an empty input.
- `summarizeTextHuggingFace(apiKey, text)` accepts a JSON response with a non-empty
  `summary_text`. It tries a failed request at most three times (five-second
  pause between retries) and reports a failure rather than including an error
  string in the final summary.
- The main loop also waits five seconds before each request
  (`pauseBetweenRequests`). A delay mitigates but cannot guarantee avoidance of
  rate limits.
- Chunk summaries are concatenated; there is no second-pass global summary or
  guarantee of factual correctness.

## Repository contents

| Path | Purpose |
| --- | --- |
| `malab-doc-summarizer-hf-api.mlx` | MATLAB Live Script |
| `API_KEY.txt` | Local token file; intentionally not tracked |
| `models/` | Model notes and workflow diagram |
| `entire-flow.jpg` | Overall flow |
| `tests/test_live_script.py` | Offline regression checks for the Live Script package |

## Offline validation

```sh
python3 -m unittest discover -s tests -v
```

These standard-library tests inspect the actual zipped MATLAB Live Script:
package integrity, XML parsing, the request format, non-empty chunk guards,
and the absence of token-shaped strings and token logging in XML. They do not
run MATLAB's tokenizer or make inference requests. Open the script in MATLAB
R2024b with Text Analytics Toolbox for full end-to-end validation.

## Troubleshooting

- Missing/empty `API_KEY.txt`: verify the current folder and first line.
- Authorization failures: verify token permissions. Never paste the token
  into an issue or screenshot.
- Model not served: choose a currently available summarization model from the
  [Hugging Face guide](https://huggingface.co/docs/inference-providers/en/tasks/summarization).
- Oversized input: decrease the MATLAB-token budget or split oversized source
  sentences. MATLAB tokens and model subword tokens differ.
- Exhausted retries: check your network, provider availability, token and
  configured model, and adjust the pause before retrying.

## License

[Apache-2.0](LICENSE.md).

# llm-based-doc-summarizer docs

> **LLM-based Document Summarizer** — HTML 문서를 내려받아 본문을 뽑고, 문장 단위 청크로 나눠 Hugging Face 추론 API로 청크마다 요약한 뒤 합치는 **MATLAB Live Script** 프로젝트의 문서·시각화 허브입니다. 이 폴더의 SVG 4장은 저장소의 `.mlx` 패키지·`README.md`·`models/`·`tests/`를 실행 시점에 읽어 만든 것이며, 추론 API를 호출하거나 MATLAB을 실행해 새로 측정한 값은 없습니다.

![LLM 문서 요약기 설정·모델 대시보드: chunkSize 300, maxRetries 3, Timeout 30초, 출력 너비 80자, 청크 사이 5초, 오프라인 테스트 4개, 모델 노트 5종(계열별), 문서 줄 수](figures/docs-summarizer-dashboard.svg)

<sub>📊 설정·모델 대시보드 ([`figures/make_figures.py`](figures/make_figures.py)): 설정값은 Live Script(`malab-doc-summarizer-hf-api.mlx`) 본문에서, 모델 5종은 [`../models/README.md`](../models/README.md)의 `### 1. **…**` 항목에서, 줄 수는 각 파일에서 직접 셉니다.</sub>

## 한눈에 보기

| 항목 | 값 | 근거 |
|---|---|---|
| 실행 형태 | MATLAB R2024b Live Script 1개 (`malab-doc-summarizer-hf-api.mlx`, 원래 파일명) | `README.md` §Getting started |
| 필요 툴박스 | Text Analytics Toolbox — `extractHTMLText`, `tokenizedDocument`, `splitSentences`, `joinWords`, `doclength` | `README.md` §Requirements |
| 예제 모델 | `facebook/bart-large-cnn` — `router.huggingface.co/hf-inference/models/facebook/bart-large-cnn` | Live Script `summarizeTextHuggingFace`, `README.md` §Model and endpoints |
| 청크 예산 | `chunkSize = 300` (대략 MATLAB 토큰 수 — 모델 서브워드 토큰과 다름) | Live Script section 2 |
| 요청 설정 | `Timeout` 30초, JSON `{'inputs', text}`, `maxRetries = 3`, 재시도 사이 `pause(5)` | Live Script 3.1 |
| 청크 사이 대기 | `pauseBetweenRequests = 5`초 (503 완화 목적) | Live Script section 6 |
| 출력 | 최종 요약을 **80자** 폭으로 잘라 한 줄씩 표시 | Live Script section 8 |
| 오프라인 테스트 | `tests/test_live_script.py` — **4개** 테스트 | `python3 -m unittest discover -s tests -v` |
| 모델 노트 | `models/README.md` 5종 + `models/pegasus-xsum-model.md` | `models/` |
| 시각화 | **SVG 4장** + 표준 라이브러리 생성기 | [`figures/make_figures.py`](figures/make_figures.py) |

## 파이프라인 (URL → 청크 요약 → 합친 요약)

![파이프라인: webread 30초 → extractHTMLText → tokenizedDocument·splitSentences → createChunks(300) → 5초 대기 → HF 라우터 bart-large-cnn → 최대 3회 재시도 → summary_text 검사 → strjoin → 80자 줄바꿈 출력](figures/docs-summarizer-pipeline.svg)

<sub>근거: 루트 `README.md` §Processing and error behavior 와 Live Script 섹션 1–8(문서 텍스트 252줄, 머리 10개 — 1 Read a HTML file · 2 User Setting · 3 Helper Function(3.1 summarizeTextHuggingFace, 3.2 createChunks) · 4 Downloading and Preprocessing · 5 Splitting · 6 Summarizing Each Chunk · 7 Combining · 8 Final Summary).</sub>

| 단계 | Live Script에서 하는 일 | 핵심 값 |
|---|---|---|
| 1. URL 읽기 | `webread(url, weboptions('Timeout', 30))` | 예제 `https://www.gutenberg.org/files/11/11-h/11-h.htm` (Alice in Wonderland); arXiv HTML 샘플은 주석 |
| 2. 텍스트 추출 | `extractHTMLText(string(webContent))` | 원문 길이를 문자 수로 표시 |
| 3. 문장 분리 | `tokenizedDocument` → `splitSentences` → `doclength` | 문장별 토큰 수 합산 |
| 4. 청크 묶기 | `createChunks(longText, chunkSize)` | 300까지 누적, 넘으면 새 청크; 빈 청크 제외; 문장 하나가 300 초과면 오류 |
| 5–6. 요약 루프 | 청크마다 `pause(5)` 후 `summarizeTextHuggingFace(apiKey, chunk)` | `pauseBetweenRequests = 5`초 |
| 6. HF 호출 | `webwrite(url, struct('inputs', text), options)` | Authorization Bearer, MediaType application/json, Timeout 30초 |
| 7. 재시도 | `for attempt = 1:maxRetries` … `pause(5)` | `maxRetries = 3` |
| 8. 응답 검사 | `response(1).summary_text` — 비었으면 error | 빈 요약 오류 메시지 |
| 9–10. 합치기·출력 | `strjoin(string(summarizedChunks), ' ')` → 80자씩 `extractBetween` | 2차 전역 요약 없음 |

### 헬퍼 함수 2개

| 함수 | 입력 → 출력 | 동작 |
|---|---|---|
| `summarizeTextHuggingFace(apiKey, text)` | 텍스트 → 요약 문자열 | HF 라우터 `facebook/bart-large-cnn`에 JSON `inputs`로 POST, 최대 3회 시도(5초 간격), 빈 응답이면 오류 |
| `createChunks(text, chunkSize)` | 긴 텍스트, 300 → 셀 배열 | `tokenizedDocument`→`splitSentences`→`doclength`로 문장을 모아 예산까지 누적, 문장이 예산을 넘으면 오류로 중단 |

## 오류 처리·토큰 보호 규칙

![오류 처리 가드: API_KEY.txt 없음·빈 줄 → error, 빈 문서 → error, 문장이 chunkSize 초과 → error, 빈 응답 → error 후 재시도, 3회 실패 → error, 토큰 미출력·.gitignore·배포 GIF 제거](figures/docs-summarizer-guards.svg)

<sub>근거: Live Script 2·3.1·3.2·5, [`../tests/test_live_script.py`](../tests/test_live_script.py)의 4개 테스트(`test_package_and_xml_integrity`, `test_no_tokens_or_unsafe_token_logging`, `test_json_summarization_endpoint`, `test_empty_inputs_and_retry_failures_are_guarded`), `README.md` §Token security.</sub>

| 가드 | 스크립트 동작 | 테스트가 확인하는 것 |
|---|---|---|
| API 키 파일 | `API_KEY.txt`가 없거나 첫 줄이 비면 오류. `disp('API key loaded (not displayed).')`로 값은 출력하지 않음 | `API_KEY.txt`가 `.gitignore`에 있음, `disp(...apiKey)` 없음, `hf_…` 형태 토큰 문자열 없음 |
| 빈 문서 | `isempty(chunks)` → error `No text to summarize was extracted from the URL.` | `if isempty(chunks)` 존재 |
| 문장 초과 | `sentenceSize > chunkSize` → error, 문장 분할·예산 조정 안내 | `if sentenceSize > chunkSize` 존재 |
| 빈 응답 | `ismissing(summary)` 또는 길이 0 → error → 다음 시도 | 빈 청크 가드 `strlength(strtrim(currentChunk)) > 0` 2회 이상 |
| 3회 실패 | `error('Summarization failed after three attempts. …')` | `maxRetries = 3`, 해당 오류 문구 존재, 과거 `Summary failed: API call error` 문구는 없음 |
| 요청 형식 | `https://router.huggingface.co/hf-inference/models/facebook/bart-large-cnn`, `'MediaType','application/json'`, `struct('inputs', text)`, `response(1).summary_text` | 구 `api-inference.huggingface.co` 미사용 확인 |

```bash
# 오프라인 회귀 테스트 (표준 라이브러리만 사용, MATLAB 불필요)
python3 -m unittest discover -s tests -v
```

> [!WARNING]
> 과거 시연 GIF는 녹화 화면에 토큰이 보여 **현재 브랜치에서 제거**되었습니다(`README.md` §Token security, 테스트가 파일 부재를 확인). 토큰을 커밋했거나 Live Editor 출력에 노출했다면 즉시 폐기·재발급하고 저장된 출력을 지우세요.

## 모델 노트 (`models/`)

| 모델 | 계열 | 문서가 적은 특징 |
|---|---|---|
| `google/pegasus-xsum` | PEGASUS | XSum(약 227,000개 BBC 기사)으로 파인튜닝, 초간결 요약 — 상세 설명 [`../models/pegasus-xsum-model.md`](../models/pegasus-xsum-model.md) |
| `facebook/bart-large-cnn` | BART | CNN/Daily Mail 파인튜닝, 긴 글의 일관된 요약 — **현재 Live Script의 예제 모델** |
| `t5-base` | T5 | Text-to-Text Transformer, 다양한 텍스트-텍스트 작업 |
| `sshleifer/distilbart-cnn-12-6` | BART | BART 증류판, 더 작고 빠름 |
| `google/pegasus-large` | PEGASUS | 여러 데이터셋 파인튜닝, 긴 문서에 강함 |

<sub>목록과 특징 설명은 [`../models/README.md`](../models/README.md)의 기재 그대로입니다. 모델 카드의 존재가 HF Inference의 제공을 보장하지 않으므로, 모델을 바꿀 때는 현재 제공 목록을 확인하라고 문서가 안내합니다.</sub>

| 저장소의 흐름 이미지 | 무엇인지 |
|---|---|
| [`../entire-flow.jpg`](../entire-flow.jpg) | 루트 README가 붙인 전체 흐름 일러스트(생성형 이미지 — 문구 상당수가 판독 불가한 장식용 그림). 실제 동작 근거로 쓰지 않고 아래 파이프라인 SVG를 대신 참고하세요. |
| [`../models/doc-llm-operation-flow.jpg`](../models/doc-llm-operation-flow.jpg) | `models/README.md`가 붙인 일반 LLM 문서 요약 순서도(소설 코퍼스 → 전처리 → 특징 추출 → LLM → 요약 전략 → 품질 검사). **이 MATLAB 스크립트의 실제 구현(300토큰 청크·3회 재시도·2차 요약 없음)과는 다른 일반 개념도**입니다. |

## 저장소 구성

![저장소 구성: 루트 5파일 327줄, models 3파일 95줄, tests 1파일 72줄, assets 1파일 0줄](figures/docs-summarizer-repo-map.svg)

<sub>2027-01-03 `995853e` 트리를 직접 세어 산출(`.git`·`docs` 제외). 루트 5파일 = README 125줄 + LICENSE 202줄 + `.gitignore` + `.mlx` + `entire-flow.jpg`.</sub>

```text
malab-doc-summarizer-hf-api.mlx   MATLAB Live Script (R2024b) — 문서 텍스트 252줄, 머리 10개
API_KEY.txt                       로컬 토큰 파일 (git-ignored, 추적 안 함)
README.md                         사용법·모델·오류 처리·오프라인 검증 (125줄)
models/README.md                  5개 요약 모델 메모 + 흐름 이미지
models/pegasus-xsum-model.md      pegasus-xsum / XSum 상세 설명 (69줄)
tests/test_live_script.py         오프라인 회귀 테스트 4개 (72줄)
entire-flow.jpg                   전체 흐름 일러스트
docs/                             이 허브 + SVG 4장 + make_figures.py
```

## 알아둘 점

- **오프라인 검증만 했습니다.** 저장소 README도 "endpoint and model availability were not tested against the live service as part of offline validation"이라고 밝히며, `tests/test_live_script.py`는 MATLAB 토크나이저를 실행하거나 추론 요청을 보내지 않습니다. 실제 요청에는 MATLAB R2024b + Text Analytics Toolbox + 유효한 HF 토큰이 필요합니다.
- **토큰 예산은 MATLAB 단어 토큰 기준**이고 모델의 서브워드 토큰과 다릅니다. 큰 입력은 `chunkSize`를 줄이거나 긴 문장을 나눠야 할 수 있습니다.
- **2차 전역 요약이 없습니다.** 청크 요약을 이어 붙일 뿐이라 전체 글의 사실 정확성을 보장하지 않습니다(`README.md` §Processing).
- 이 문서의 수치(300·3·5초·30초·80자)는 Live Script 본문과 README에서 읽은 설정값이며, 요약 품질 점수 같은 성능 지표는 저장소에 없습니다.
- 라이선스는 Apache-2.0입니다([`../LICENSE.md`](../LICENSE.md)).

## 재생성

```bash
python3 docs/figures/make_figures.py   # SVG 4장 재생성 (표준 라이브러리만 사용)
```

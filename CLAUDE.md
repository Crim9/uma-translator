# uma-translator — 프로젝트 헌법

## 프로젝트 개요
우마무스메(DMM 윈도우 클라이언트)의 게임 화면을 실시간 OCR로 읽어
한국어 번역을 오버레이 창에 표시하는 번역 보조 도구.

## 절대 원칙 (변경 금지)
1. **게임 파일 무수정** — 게임 설치 디렉터리의 어떤 파일도 읽거나 쓰지 않는다.
2. **메모리 접근 금지** — ReadProcessMemory, ctypes, pymem 등 프로세스 메모리 접근 일절 금지.
3. **순수 화면 캡처** — mss 라이브러리로 스크린샷만 사용한다.
4. **DeepL 무료 API만 사용** — 유료 전환 코드를 작성하지 않는다. 월 500,000자 한도를 반드시 추적한다.

## 기술 스택
| 역할 | 라이브러리 |
|------|-----------|
| 화면 캡처 | mss |
| OCR | manga-ocr (HuggingFace transformers 기반) |
| 번역 | deepl (공식 Python SDK) |
| 캐시 | sqlite3 (표준 라이브러리) |
| 단축키 | keyboard |
| 오버레이 UI | tkinter (표준 라이브러리) |
| 설정 | PyYAML |

## 아키텍처 규칙
- 모든 모듈은 `core/` 또는 `ui/` 아래에 위치한다.
- `main.py`는 조립(wiring)만 담당하고 비즈니스 로직을 포함하지 않는다.
- 각 모듈은 단일 책임 원칙(SRP)을 따른다.
- 모듈 간 통신은 반드시 정의된 인터페이스(함수 시그니처)를 통한다.
- 전역 변수 사용 금지. 상태는 클래스 인스턴스로 관리한다.

## 코딩 컨벤션
- Python 3.10+, type hints 필수
- 함수/변수: snake_case, 클래스: PascalCase
- 모든 public 함수에 docstring 작성
- 예외는 반드시 로깅 후 사용자에게 메시지 표시 (crash 금지)
- 로그: Python `logging` 모듈, 레벨은 INFO 기본

## 파일 경로 규칙
- DB: `data/cache.db` (없으면 자동 생성)
- 설정: `config.yaml` (루트)
- 로그: `data/translator.log`

## config.yaml 스키마
```yaml
deepl:
  api_key: "YOUR_DEEPL_FREE_API_KEY"  # :fx 로 끝나는 키
  monthly_limit: 500000               # 무료 한도 (문자)

hotkey:
  capture: "F2"

overlay:
  alpha: 0.85           # 투명도 0.0~1.0
  font_size: 14
  max_width: 600        # 오버레이 최대 너비(px)
  position: "top-right" # top-right | top-left | bottom-right | bottom-left

ocr:
  device: "cpu"         # cpu | cuda
```

## 모듈별 인터페이스 (변경 전 이 파일을 업데이트할 것)

### core/capture.py — ScreenCapture
```python
class ScreenCapture:
    def capture_window(self, title: str) -> PIL.Image.Image
        """DMM 창을 찾아 캡처. 창이 없으면 CaptureError 발생."""
    def capture_region(self, x: int, y: int, w: int, h: int) -> PIL.Image.Image
        """지정 영역 캡처."""
    def capture_fullscreen(self) -> PIL.Image.Image
        """전체 화면 캡처 (폴백)."""
```

### core/ocr.py — OCREngine
```python
class OCREngine:
    def __init__(self, device: str = "cpu"): ...
    def extract_text(self, image: PIL.Image.Image) -> str
        """이미지에서 일본어 텍스트 추출. 실패 시 빈 문자열 반환."""
```

### core/translator.py — Translator
```python
class Translator:
    def __init__(self, api_key: str, monthly_limit: int): ...
    def translate(self, text: str) -> TranslationResult
        """일본어 → 한국어 번역. DeepL API 호출."""
    def get_usage(self) -> tuple[int, int]
        """(사용 문자 수, 월 한도) 반환."""

@dataclass
class TranslationResult:
    original: str
    translated: str
    cached: bool
    char_count: int
```

### core/cache.py — TranslationCache
```python
class TranslationCache:
    def __init__(self, db_path: str): ...
    def get(self, text: str) -> str | None
        """캐시 히트 시 번역문 반환, 없으면 None."""
    def set(self, original: str, translated: str) -> None
        """번역 결과 저장."""
    def get_stats(self) -> dict
        """{'total': int, 'size_bytes': int} 반환."""
```

### core/hotkey.py — HotkeyManager
```python
class HotkeyManager:
    def register(self, key: str, callback: Callable[[], None]) -> None
        """단축키 등록."""
    def start(self) -> None
        """리스너 스레드 시작."""
    def stop(self) -> None
        """리스너 스레드 종료."""
```

### ui/overlay.py — OverlayWindow
```python
class OverlayWindow:
    def __init__(self, config: dict): ...
    def show(self, original: str, translated: str, cached: bool) -> None
        """번역 결과 표시. 이미 표시 중이면 내용 갱신."""
    def hide(self) -> None
    def run(self) -> None
        """tkinter 메인 루프 (별도 스레드에서 호출)."""
```

## 금지 사항
- `pywin32`의 `ReadProcessMemory` 또는 `WriteProcessMemory` 호출 금지
- 게임 프로세스에 `DLL Inject` 금지
- `requests`로 DeepL 비공개 엔드포인트 직접 호출 금지 (공식 SDK만)
- 하드코딩된 API 키 금지 (반드시 config.yaml에서 읽기)
- 테스트 없는 translator.py, cache.py 수정 금지

## 테스트 요구사항
- `tests/test_ocr.py` : 샘플 이미지 → 텍스트 추출 검증
- `tests/test_translator.py` : mock DeepL 응답으로 번역 흐름 검증
- `tests/test_cache.py` : 캐시 hit/miss/저장 검증
- 실행: `python -m pytest tests/`

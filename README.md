# Turkish Typing Trainer (터키어 Q 키보드 전문 오프라인 타자 연습 프로그램)

**Turkish Typing Trainer**는 한컴타자연습의 체계적인 단계별 학습, Monkeytype의 깔끔하고 미니멀한 화면, Keybr의 개인별 취약 문자 분석을 하나로 결합한 **완전 오프라인 터키어 Q 키보드 전문 타자 연습 프로그램**입니다.

인터넷 연결, 회원가입, 외부 유료 API 없이 내 컴퓨터에서 바로 실행되며, 한국에서 흔히 쓰는 일반 영문(ANSI) 키보드를 그대로 사용하더라도 프로그램 내부에서 자동으로 터키어 Q 배열(`ç, ğ, ı, İ, ö, ş, ü`)로 변환하여 연습할 수 있습니다.

---

## 주요 특징

- **정확한 터키어 Q 입력 시스템**: 점 있는 `i ↔ İ`와 점 없는 `ı ↔ I`를 완벽히 구별하며, `ISO(105키)`와 `ANSI(104키)` 물리 키보드 모두 지원합니다.
- **14단계 추천 커리큘럼 & 자유 연습**: 초보자는 별도 설정 없이 1단계부터 차근차근 배우고, 숙련자는 원하는 행·손가락·단어 길이·특정 키만 골라 연습할 수 있습니다.
- **자리별 실제 터키어 단어(54,306단어) & 원클릭 뜻 보기**: 기본열 전용(294개), 윗열 전용(118개), 기본+윗열(6,118개), 아랫열 고비중(1,056개) 등 총 **54,306단어**(영어 뜻 22,432건 · 한국어 뜻 9,278건)와 **3,975건의 문장·문단**(단문 2,408 · 장문 1,204 · 문단 363)을 완전 오프라인으로 내장했습니다. 상단 버튼 하나로 단어 뜻(`끔 / 영어 / 한국어 / 영+한`)을 전환할 수 있으며 뜻은 채점에서 제외됩니다.
- **개인별 취약 문자 분석 & 키보드 히트맵**: 연습하지 않은 키(회색)와 자주 틀리는 취약 키(붉은색), 숙련된 키(푸른색)를 명확히 구분하고 취약 문자를 자동으로 집중 출제합니다.
- **5종의 미니멀 2D 타자 게임**: 낙하 타자(속도), 우주 슈팅(콤보), 풍선 터뜨리기(정확도), 타자 레이싱(페이스·고스트 경쟁), 두더지 잡기(반응속도) 게임을 제공합니다.
- **개인 단어장 및 제외 단어 관리**: 즐겨찾기, 오타 단어 모음뿐 아니라 원치 않는 단어를 모든 자동 출제와 게임에서 즉시 제외할 수 있습니다.
- **14개 다국어 인터페이스 & 3종 테마**: 한국어, 터키어, 영어, 아랍어(RTL) 등 14개 UI 언어와 라이트 / 다크 / 친근한 학습 테마를 지원합니다.

---

## 초보자를 위한 빠른 설치 및 실행 안내 (Windows 11 / 10)

### 1. 소스코드 환경에서 바로 실행하기
터미널(PowerShell)을 열고 프로젝트 폴더에서 아래 명령어를 순서대로 입력하면 프로그램이 실행됩니다.

```powershell
cd C:\Users\SunQ\Desktop\TurkishTyping
.\.venv\Scripts\python.exe main.py
```

*(만약 처음 내려받아 `.venv` 폴더가 없다면 아래 명령으로 한 번만 설치해 주세요.)*
```powershell
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

### 2. 포터블(무설치) 모드로 사용하기
프로그램 폴더 안에 빈 `portable.flag` 파일을 만들거나 `portable_data` 폴더를 생성하면, 다른 PC에 USB로 옮겨 다녀도 모든 학습 기록과 설정이 해당 폴더 안에 안전하게 보관됩니다.

### 3. Linux (x86-64 / ARM64 Raspberry Pi 등) 실행 방법
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
# 만약 ARM64 배포판의 glibc 버전 차이로 PyPI wheel 설치가 안 될 경우:
# sudo apt install python3-pyside6.qtwidgets python3-pyside6.qtgui python3-pyside6.qtcore
# python3 -m venv --system-site-packages .venv
python3 main.py
```

---

## 주요 단축키

- `Esc`: 연습/게임 일시 정지 또는 이전 화면으로 돌아가기
- `F11`: 전체 화면 전환 / 해제
- 다른 프로그램 창을 클릭하면 진행 중인 타자 연습이 **자동으로 일시 정지**되어 기록이 망가지지 않습니다.

---

## 프로젝트 문서 안내

| 문서 | 설명 |
| :--- | :--- |
| [PRD.md](PRD.md) | v1.1 전체 제품 및 기능 요구사항 명세 |
| [ARCHITECTURE.md](ARCHITECTURE.md) | 내부 모듈 구조 및 설계 원칙 |
| [UI_SPEC.md](UI_SPEC.md) | 화면 구성, 테마, 키보드 색상 규칙 |
| [DATABASE.md](DATABASE.md) | SQLite 테이블 및 백업·마이그레이션 구조 |
| [CURRICULUM.md](CURRICULUM.md) | 14단계 추천 학습 과정 상세 |
| [ALGORITHMS.md](ALGORITHMS.md) | WPM, 숙련도 판정, 적응형 출제 공식 |
| [DECISIONS.md](DECISIONS.md) | 아키텍처 설계 결정 및 승인 기록 |
| [SOURCES.md](SOURCES.md) | 오픈소스 및 언어 데이터 출처 검증 |
| [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) | LGPLv3(PySide6) 및 외부 라이선스 고지 |
| [TASKS.md](TASKS.md) / [TESTS.md](TESTS.md) | 개발 체크리스트 및 테스트 기준 |
| [PROGRESS.md](PROGRESS.md) / [CHANGELOG.md](CHANGELOG.md) | 진행 현황 및 변경 이력 |

## 라이선스

자체 소스코드는 [MIT License](LICENSE)를 따르며, 외부 라이브러리 고지는 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)를 참고하세요.

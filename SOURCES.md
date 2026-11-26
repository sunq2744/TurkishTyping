# SOURCES.md — 오픈소스 참고 프로젝트 및 데이터 출처 검증 기록 (v1.1)

본 문서는 개발 초기 실제 HTTP 응답 및 라이선스 조사를 통해 검증한 외부 오픈소스 및 언어 데이터 출처를 기록한다. (검증일: 2026-11-26)

## 1. 참고 오픈소스 소프트웨어 검증 결과

> **원칙**: 아래 5개 타자 프로그램은 모두 GPL 계열 라이선스이므로, 본 프로젝트(MIT License)에서는 **소스코드를 일절 복사하지 않고** 교육 흐름·UX 아이디어만 참고하여 독립 구현하였다.

| 프로젝트 | 공식 저장소 / URL | HTTP 상태 | 확인된 라이선스 | 활용 범위 (설계 개념만 참조) |
| :--- | :--- | :---: | :--- | :--- |
| **Klavaro** | https://klavaro.sourceforge.io/ | 200 OK | GPL-3.0-or-later | 기초 자리 단계 구성 개념 참고 |
| **Keybr** | https://github.com/aradzie/keybr.com | 200 OK | GPL-3.0 | 개인별 문자 숙련도 지수 및 적응형 출제 아이디어 참고 |
| **Monkeytype** | https://github.com/monkeytypegame/monkeytype | 200 OK | GPL-3.0 | 미니멀 타이핑 화면 배치 및 표준 5문자 WPM 검정 개념 참고 |
| **KTouch** | https://invent.kde.org/education/ktouch | 200 OK | GPL-2.0-or-later | 담당 손가락 안내 표시 개념 참고 |
| **Tux Typing** | https://github.com/tux4kids/tuxtype | 200 OK | GPL-2.0-or-later | 낙하 단어형 교육 게임 개념 참고 |

## 2. 런타임 및 개발 라이브러리 검증 결과

| 패키지 | 버전 (설치 검증) | 라이선스 | 플랫폼 호환성 및 비고 |
| :--- | :--- | :--- | :--- |
| **Python 표준 라이브러리** (`sqlite3`, `wave`, `json`, `csv`, `unicodedata`) | 3.12.9 | PSF-2.0 | Windows 10/11, Linux x86-64/ARM64 기본 내장 |
| **PySide6-Essentials** | 6.12.0 | LGPL-3.0-only | Windows x64 검증 완료. Linux x86-64/ARM64 PyPI wheel 또는 배포판 `python3-pyside6` 지원. 동적 링크(`--onedir`) 배포 준수. |
| **pytest / pytest-qt** | 9.2.0 / 4.5.0 | MIT | 개발/테스트 전용 의존성 (배포 바이너리 미포함) |

## 3. 키보드 배열 및 어휘·문장 데이터 출처

1. **터키어 Q 키보드 표준 (`layouts/turkish_q.json`)**
   - 기준: 터키 표준원(TSE) TS 2117 및 Microsoft Windows `KBDTUQ` 물리/논리 키 매핑 명세 (사실적 표준 배열 정보, 저작권 제한 없음).
2. **초기 검증용 터키어 단어 및 문장 시드 (`dictionaries/seed_words.json`, `dictionaries/seed_sentences.json`)**
   - 초기 시스템 검증 및 오프라인 기본 제공을 위해 일상 고빈도 터키어 어휘와 영어·한국어 뜻, 일상 예문을 직접 큐레이션·검수하여 구축 (`CC0-1.0 / MIT` 자체 제작 검증 시드).
   - 모든 행별 분류(`home_only`, `top_only`, `home_top`, `bottom_ratio`), 글자 수, 담당 손가락 비중은 `scripts/build_dictionary.py`를 통해 `turkish_q.json` 기준으로 100% 자동 계산·검증한다.
3. **향후 대용량 확장(50,000+ 단어) 시 승인된 외부 공개 코퍼스 파이프라인**
   - `rspeer/wordfreq` (https://github.com/rspeer/wordfreq, HTTP 200 확인): 코드 Apache-2.0 / 빈도 데이터 CC BY-SA 4.0 (SUBTLEX 등 저작자 표기 필수).
   - `Kaikki.org / Wiktionary` (https://kaikki.org/dictionary/Turkish/): CC BY-SA 4.0 (터키어 품사·영/한 뜻 확장 시 출처 및 동일조건변경허락 고지 필수).
   - `Tatoeba` (https://tatoeba.org): CC BY 2.0 FR (예문 확장 시 기여자/Tatoeba 출처 명시 필수).
   - `savasy/TurkishWordFreq` (https://github.com/savasy/TurkishWordFreq, HTTP 200 확인): 저장소 내 명시적 LICENSE 파일 부재 여부 확인 후 라이선스 미명시 시 직접 재배포에서 제외하고 `wordfreq`/`Wiktionary` 검증 데이터만 사용한다.

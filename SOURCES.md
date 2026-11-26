# SOURCES.md — 오픈소스 참고 프로젝트 및 데이터 출처 검증 기록 (v1.2 확장 코퍼스 반영)

본 문서는 개발 초기 및 대규모 어휘·문장 코퍼스 확장 단계에서 실제 HTTP 응답, SHA-256 체크섬, 라이선스 조사를 통해 검증한 외부 오픈소스 및 언어 데이터 출처를 기록한다. (최종 갱신일: 2026-11-26)

---

## 1. 참고 오픈소스 소프트웨어 검증 결과

> **원칙**: 아래 5개 타자 프로그램은 모두 GPL 계열 라이선스이므로, 본 프로젝트(MIT License)에서는 **소스코드를 일절 복사하지 않고** 교육 흐름·UX 아이디어만 참고하여 독립 구현하였다.

| 프로젝트 | 공식 저장소 / URL | HTTP 상태 | 확인된 라이선스 | 활용 범위 (설계 개념만 참조) |
| :--- | :--- | :---: | :--- | :--- |
| **Klavaro** | https://klavaro.sourceforge.io/ | 200 OK | GPL-3.0-or-later | 기초 자리 단계 구성 개념 참고 |
| **Keybr** | https://github.com/aradzie/keybr.com | 200 OK | GPL-3.0 | 개인별 문자 숙련도 지수 및 적응형 출제 아이디어 참고 |
| **Monkeytype** | https://github.com/monkeytypegame/monkeytype | 200 OK | GPL-3.0 | 미니멀 타이핑 화면 배치 및 표준 5문자 WPM 검정 개념 참고 |
| **KTouch** | https://invent.kde.org/education/ktouch | 200 OK | GPL-2.0-or-later | 담당 손가락 안내 표시 개념 참고 |
| **Tux Typing** | https://github.com/tux4kids/tuxtype | 200 OK | GPL-2.0-or-later | 낙하 단어형 교육 게임 개념 참고 |

> **배제된 외부 저장소**: `https://github.com/savasy/TurkishWordFreq` (HTTP 200 확인, GitHub API 조회 결과 명시적 `LICENSE` 파일 없음 `None` 확인 → 라이선스 불명확 데이터 무단 사용 금지 원칙에 따라 재배포 대상에서 완전히 배제함).

---

## 2. 런타임 및 빌드 라이브러리 검증 결과

| 패키지 | 버전 (설치 검증) | 라이선스 | 용도 및 비고 |
| :--- | :--- | :--- | :--- |
| **Python 표준 라이브러리** (`sqlite3`, `wave`, `gzip`, `bz2`, `json`, `csv`, `unicodedata`) | 3.12.9 | PSF-2.0 | 런타임 내장 |
| **PySide6-Essentials** | 6.12.0 | LGPL-3.0-only | 런타임 GUI (`--onedir` 동적 링크 준수) |
| **pytest / pytest-qt** | 9.2.0 / 4.5.0 | MIT | 개발·테스트 전용 (배포 미포함) |
| **wordfreq** | 3.1+ | Apache-2.0 (코드) / CC BY-SA 4.0 (빈도 데이터) | 오프라인 사전 빌드 스크립트(`scripts/build_expanded_corpus.py`) 전용 |

---

## 3. 수록 사전 및 문장·문단 코퍼스 출처 및 무결성 정보

원본 파일별 정확한 바이트 크기와 SHA-256 전체 해시는 `dictionaries/corpus_manifest.json`에 자동 기록된다.

### 3.1 초기 핵심 검증 시드 (`data_tier = 'verified_seed'`)
- **파일**: `dictionaries/seed_words.json` (306단어), `dictionaries/seed_sentences.json` (15문장·문단)
- **라이선스**: MIT / CC0-1.0 (프로젝트 자체 검수 제작)

### 3.2 대규모 확장 터키어 어휘 및 영·한 뜻 데이터팩 (`data_tier = 'expanded'`)
- **가공 배포 파일**: `dictionaries/expanded_words.jsonl.gz` (54,000단어, 시드 합산 **총 54,306단어**)
- **원본 다운로드 출처 및 검증된 SHA-256 (앞 16자리)**:
  1. **English Wiktionary — Turkish Extraction (Kaikki.org / wiktextract)**
     - URL: `https://kaikki.org/dictionary/Turkish/kaikki.org-dictionary-Turkish.jsonl.gz` (`sha256: ccaa8909f6f6ad34...`)
     - 라이선스: **CC BY-SA 4.0** (Wiktionary Contributors; extracted by Tatu Ylönen, kaikki.org)
  2. **Turkish Wiktionary Raw Extraction (Kaikki.org / wiktextract)**
     - URL: `https://kaikki.org/trwiktionary/raw-wiktextract-data.jsonl.gz` (`sha256: 8404795fcb0e7a67...`)
     - 라이선스: **CC BY-SA 4.0** (Vikisözlük / Wiktionary Contributors)
  3. **Korean Wiktionary Raw Extraction (Kaikki.org / wiktextract)**
     - URL: `https://kaikki.org/kowiktionary/raw-wiktextract-data.jsonl.gz` (`sha256: 09d515e5f601058d...`)
     - 라이선스: **CC BY-SA 4.0** (한국어 위키낱말사전 기여자)
  4. **wordfreq Empirical Turkish Frequency List**
     - URL: `https://github.com/rspeer/wordfreq`
     - 라이선스: **Apache-2.0** (코드) / **CC BY-SA 4.0** (Exquisite Corpus / Luminoso Technologies / Robyn Speer; Wikipedia, SUBTLEX, OpenSubtitles 기반 빈도 순위)

### 3.3 대규모 확장 문장 및 문단 데이터팩
- **가공 배포 파일**: `dictionaries/expanded_sentences.jsonl.gz` (시드 합산 **총 3,975건**: 짧은 문장 2,408건, 긴 문장 1,204건, 문단 363건)
- **원본 다운로드 출처 (Tatoeba Project Exports)**:
  - `https://downloads.tatoeba.org/exports/per_language/tur/tur_sentences.tsv.bz2` (`sha256: 9da48b18a1df4876...`)
  - `https://downloads.tatoeba.org/exports/per_language/eng/eng_sentences.tsv.bz2` (`sha256: 0c4d3b18152bd650...`)
  - `https://downloads.tatoeba.org/exports/per_language/kor/kor_sentences.tsv.bz2` (`sha256: 453d31fcd3e0b70b...`)
  - `tur-eng_links.tsv.bz2`, `tur-kor_links.tsv.bz2`, `eng-kor_links.tsv.bz2`
  - **라이선스**: **Creative Commons Attribution 2.0 France (CC BY 2.0 FR)** — Tatoeba.org 및 자원봉사 기여자 저작자 표시 준수.

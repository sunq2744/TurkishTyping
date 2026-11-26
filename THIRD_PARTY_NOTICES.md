# THIRD_PARTY_NOTICES.md — 외부 오픈소스 및 데이터 라이선스 고지 (v1.2)

본 프로그램(`Turkish Typing Trainer`)의 자체 소스코드는 **MIT License** 하에 배포되며, 아래의 서드파티 오픈소스 라이브러리(동적 링크) 및 공개 언어 코퍼스 데이터를 각각의 원래 라이선스 조건에 따라 사용·고지합니다.

---

## 1. PySide6-Essentials / Qt for Python (Qt 6)

- **공식 웹사이트**: https://www.qt.io/qt-for-python
- **라이선스**: GNU Lesser General Public License v3.0 (LGPL-3.0-only)
- **고지 및 사용자 권리 안내**:
  1. 본 프로그램은 Qt Company에서 제공하는 `PySide6-Essentials` 및 `shiboken6` 라이브러리를 수정 없이 동적 링크(Shared Libraries / `.dll` / `.so`) 방식으로 사용합니다.
  2. 사용자는 LGPLv3 조항에 따라 본 프로그램의 배포 폴더(`--onedir` 포터블/설치 디렉터리) 내에 포함된 PySide6 및 Qt 공유 라이브러리 파일을 호환되는 다른 버전이나 직접 수정·빌드한 라이브러리로 자유롭게 교체하여 실행할 권리가 있습니다.
  3. PySide6 및 Qt의 원본 소스코드는 https://code.qt.io/ 에서 다운로드할 수 있으며, LGPLv3 전문은 https://www.gnu.org/licenses/lgpl-3.0.txt 에서 확인할 수 있습니다.

---

## 2. 어휘 사전 데이터 (`dictionaries/expanded_words.jsonl.gz`)

수록된 확장 어휘 사전(54,000단어 및 영·한 뜻풀이, 빈도 순위)은 아래의 공개 오픈 데이터로부터 추출·정제되었으며, 결과 파생 어휘 데이터베이스 파일(`dictionaries/expanded_words.jsonl.gz`)은 **Creative Commons Attribution-ShareAlike 4.0 International (CC BY-SA 4.0)** 라이선스 하에 제공됩니다. (프로그램 자체 Python 소스코드는 독립된 MIT 라이선스를 유지합니다.)

1. **Wiktionary / Vikisözlük / 한국어 위키낱말사전 (via Kaikki.org & wiktextract)**
   - 출처: https://en.wiktionary.org/ , https://tr.wiktionary.org/ , https://ko.wiktionary.org/ , https://kaikki.org/
   - 저작자: Wiktionary Contributors (구조화 추출 도구 `wiktextract` 개발자: Tatu Ylönen)
   - 라이선스: **CC BY-SA 4.0** (https://creativecommons.org/licenses/by-sa/4.0/)
   - 변경 내역: 터키어 Q 키보드 유효 문자 정규화, 비속어·오타 제거, 키보드 행/손가락 비중 메타데이터 자동 산출 및 간결한 영·한 뜻풀이 정제.
2. **wordfreq (Turkish Word Frequency Data)**
   - 출처: https://github.com/rspeer/wordfreq
   - 저작자: Robyn Speer / Luminoso Technologies (Exquisite Corpus; Wikipedia, OpenSubtitles 2018, SUBTLEX 기반)
   - 라이선스: 코드 **Apache License 2.0**, 빈도 데이터 **CC BY-SA 4.0**

---

## 3. 문장 및 문단 연습 데이터 (`dictionaries/expanded_sentences.jsonl.gz`)

수록된 확장 터키어 문장 및 문단 코퍼스(3,960건 및 영어·한국어 대역문)는 **Tatoeba 프로젝트**에서 추출·정제되었습니다.

- **출처**: https://tatoeba.org/ (https://downloads.tatoeba.org/exports/)
- **저작자**: Tatoeba.org and its volunteer contributors
- **라이선스**: **Creative Commons Attribution 2.0 France (CC BY 2.0 FR)** (https://creativecommons.org/licenses/by/2.0/fr/)
- **변경 내역**: 터키어 Q 키보드 표준 문장부호 정규화, 비속어 필터링 및 길이별(단문·장문·문단) 분류.

---

## 4. Python 런타임 및 자체 제작 에셋

- **Python Runtime & Standard Library** (https://www.python.org/) — PSF-2.0 License
- **내장 타건음 및 효과음 (`core/sound_manager.py`)** — 외부 음원 미사용, 수학적 파형 합성 자체 생성 에셋 (MIT / Public Domain)
- **초기 핵심 검증 시드 (`dictionaries/seed_words.json`, `dictionaries/seed_sentences.json`)** — 자체 검수 제작 (MIT / CC0-1.0)

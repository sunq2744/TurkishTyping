# THIRD_PARTY_NOTICES.md — 외부 오픈소스 및 데이터 라이선스 고지 (v1.1)

본 프로그램(`Turkish Typing Trainer`)의 자체 소스코드는 **MIT License** 하에 배포되며, 아래의 서드파티 오픈소스 라이브러리를 동적 링크 형태로 사용합니다.

---

## 1. PySide6-Essentials / Qt for Python (Qt 6)

- **공식 웹사이트**: https://www.qt.io/qt-for-python
- **라이선스**: GNU Lesser General Public License v3.0 (LGPL-3.0-only)
- **고지 및 사용자 권리 안내**:
  1. 본 프로그램은 Qt Company에서 제공하는 `PySide6-Essentials` 및 `shiboken6` 라이브러리를 수정 없이 동적 링크(Shared Libraries / `.dll` / `.so`) 방식으로 사용합니다.
  2. 사용자는 LGPLv3 조항에 따라 본 프로그램의 배포 폴더(`--onedir` 포터블/설치 디렉터리) 내에 포함된 PySide6 및 Qt 공유 라이브러리 파일을 호환되는 다른 버전이나 직접 수정·빌드한 라이브러리로 자유롭게 교체하여 실행할 권리가 있습니다.
  3. PySide6 및 Qt의 원본 소스코드는 https://code.qt.io/ 에서 다운로드할 수 있습니다.
  4. LGPLv3 전문은 https://www.gnu.org/licenses/lgpl-3.0.txt 에서 확인할 수 있습니다.

---

## 2. Python Runtime & Standard Library

- **공식 웹사이트**: https://www.python.org/
- **라이선스**: Python Software Foundation License Version 2 (PSF-2.0)

---

## 3. 개발 및 테스트 도구 (런타임 배포본 미포함)

- **pytest** (https://github.com/pytest-dev/pytest) — MIT License
- **pytest-qt** (https://github.com/pytest-dev/pytest-qt) — MIT License

---

## 4. 사운드 및 사전 데이터 라이선스 고지

- **내장 효과음 및 타건음**: 외부 상용/저작권 음원을 복제하지 않고 `core/sound_manager.py`에서 수학적 파형 합성(사인파, 감쇠 노이즈 버스트 등)으로 직접 생성하는 퍼블릭 도메인/MIT 에셋입니다.
- **내장 검증용 터키어 사전 및 예문 시드 (`dictionaries/seed_words.json`, `dictionaries/seed_sentences.json`)**: 프로젝트 자체 큐레이션 및 검증 데이터(MIT / CC0-1.0 호환).
- **외부 코퍼스 확장팩 도입 시 고지 규칙**: 추후 Wiktionary/Kaikki(CC BY-SA 4.0), Tatoeba(CC BY 2.0 FR), wordfreq(Apache-2.0 / CC BY-SA 4.0) 기반 확장 데이터팩을 병합·배포할 경우 해당 데이터 파일 헤더와 본 문서에 원저작자 및 라이선스 링크를 반드시 명시합니다.

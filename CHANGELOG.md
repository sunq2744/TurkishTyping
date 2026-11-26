# CHANGELOG.md — 변경 이력

## [1.2.0] - 2026-11-26

### Added
- **대규모 오프라인 터키어 어휘·문장·문단 코퍼스 구축 (`scripts/build_expanded_corpus.py`, `dictionaries/corpus_manifest.json`)**:
  - `Kaikki/Wiktionary`(CC BY-SA 4.0) 및 `wordfreq`(Apache-2.0 / CC BY-SA 4.0) 교차 검증을 통해 **총 54,306단어**(영어 뜻 22,432건, 한국어 뜻 9,278건) 수록.
  - `Tatoeba`(CC BY 2.0 FR) 기반 **총 3,975건 문장·문단**(단문 2,408건, 장문 1,204건, 문단 363건; 영어 번역 3,883건, 한국어 번역 2,494건) 수록 및 터키어 Q 입력 가능 문장부호 정규화 적용.
  - 인명(1,751), 지명(1,493), 외래어(3,057), 희귀어(17,549) 자동 분류 및 비속어 완전 배제 필터 적용.
- **SQLite 스키마 v3 마이그레이션 및 대용량 캐시 최적화 (`database/schema.py`, `database/repositories.py`, `core/session_manager.py`)**:
  - `executemany` 일괄 적재 및 메모리 사전 캐시 도입으로 54,306단어 환경에서도 밀리초 단위 자리별 필터링 보장.
  - 대용량 코퍼스 무결성·속도·비속어 배제·타이핑 가능 문자 전수 검증 테스트(`tests/test_expanded_corpus.py`, `TC-28`~`TC-32`) 추가.
- **라이선스 및 출처 문서 갱신**: `SOURCES.md`, `THIRD_PARTY_NOTICES.md`에 Wiktionary, wordfreq, Tatoeba 저작자 표시 및 SHA-256 검증 해시 반영.

## [1.1.0] - 2026-11-26

### Added
- v1.1 필수 개발 명세 문서 15종, 터키어 Q 입력 엔진, 14단계 커리큘럼, 자유 연습, 5종 미니멀 게임, 전체 키보드 숙련도 대시보드, 제외 단어 관리 및 `TC-01`~`TC-27` 자동화 테스트 22건 구축.

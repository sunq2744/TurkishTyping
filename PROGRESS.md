# PROGRESS.md — 실제 개발 진행 상태 및 세션 인계 기록

- **최종 갱신 시각**: 2026-11-26
- **현재 명세 버전**: v1.1
- **현재 검증 환경**: Windows 11 IoT Enterprise LTSC 24H2 (x86_64), Python 3.12.9 (`.venv`), `PySide6-Essentials 6.12.0`, `pytest 9.2.0`, `pytest-qt 4.5.0`

---

## 1. 완료된 작업 요약

### Phase 1: 조사, 환경 구축 및 설계 문서화 (완료)
- 전용 프로젝트 폴더 `C:\Users\SunQ\Desktop\TurkishTyping` 확인 및 타 프로젝트 영향 없음 확인
- Git 로컬 저장소 초기화 (`main` 브랜치) 및 `.gitignore`, `LICENSE`(MIT), `pyproject.toml`, `requirements.txt` 구성
- 전용 가상환경 `.venv` 생성 및 경량 런타임 `PySide6-Essentials 6.12.0` + 테스트 도구 설치 완료
- 외부 오픈소스 5종(GPL 확인 → 설계 개념만 참조, 코드 복사 금지) 및 사전/코퍼스 출처 검증 완료
- 필수 프로젝트 명세 문서 15종(v1.1) 작성 완료 (`PRD.md`, `AGENTS.md`, `ARCHITECTURE.md`, `UI_SPEC.md`, `DATABASE.md`, `CURRICULUM.md`, `ALGORITHMS.md`, `SOURCES.md`, `THIRD_PARTY_NOTICES.md`, `TASKS.md`, `TESTS.md`, `PROGRESS.md`, `CHANGELOG.md`, `DECISIONS.md`, `README.md`)

---

## 2. 현재 진행 및 다음 수행 작업

1. **Phase 2 구현**: `core/turkish_text.py`, `layouts/turkish_q.json`, `core/keyboard_engine.py`, `core/input_mapper.py`, `database/`, `core/typing_engine.py`, `core/i18n.py`, `ui/themes/theme_manager.py` 구현 및 단위 테스트 실행
2. **Phase 3~4 구현**: 검증된 터키어 단어/문장 시드 구축, 자리별/제외단어 출제기, 14단계 커리큘럼, 숙련도/혼동 분석기, 가상 키보드 및 대시보드 위젯 구현
3. **Phase 5~7 구현**: 5종 미니멀 타자 게임, 개인 단어장/제외단어 UI, 합성 사운드, 전체 자동화 테스트(`TESTS.md` TC-01~TC-27) 실행 검증 및 Git 커밋 기록

---

## 3. 플랫폼별 실제 검증 상태 (정직한 기록 원칙)

| 플랫폼 | 상태 | 비고 |
| :--- | :--- | :--- |
| **Windows 11 x86-64** | 진행 중 (환경 구축 완료) | 주 개발 및 자동화/GUI 실기 검증 환경 |
| **Windows 10 x86-64** | 미실행 (호환 API 준수) | Win32 표준 API 및 Qt6 호환 범위 내에서 구현 |
| **Linux x86-64** | 미실행 (호환 설계 반영) | OS 경로 분리(`pathlib`), 크로스플랫폼 오디오 폴백 적용 |
| **Linux ARM64 (SBC)** | 미실행 (호환 설계 반영) | `NumPy`/`PyQtGraph` 배제 및 `QPainter` 경량 렌더링 채택 |

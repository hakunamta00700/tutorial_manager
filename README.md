# Tutorial Manager

운영자가 반(반별 강의 코스), 단계(강의·실습·퀴즈), 접근 조건, 커뮤니케이션, 게이미피케이션을 운영할 수 있는
Django + DRF + Next.js 기반 SaaS 초기 뼈대입니다.

## 구성

- `backend/`: Django REST API
  - DRF + `djangorestframework-simplejwt` 인증
  - `drf-spectacular` API 문서
  - `django-extensions` 및 Celery 설정
  - PostgreSQL, Redis, Celery 연동
- `frontend/`: Next.js App Router + Tailwind + Shadcn 스타일 컴포넌트
- `docker-compose.yml`: `db`, `redis`, `backend`, `celery`, `frontend`
- `backend/pyproject.toml`: `uv` 기반 백엔드 패키지 관리 구성

## 빠른 실행

```bash
pip install uv
cp .env.example .env
cd backend
uv sync
cd ..
docker compose up --build
```

## 테스트 실행 (docker-compose)

```bash
cp .env.example .env
docker compose --profile test run --rm backend-test
docker compose --profile test run --rm frontend-test
docker compose --profile test up --build backend-test frontend-test
```

- 백엔드 Swagger: `http://localhost:8000/api/schema/swagger-ui/`
- 프런트: `http://localhost:3000`

## 주요 엔드포인트

- `GET /api/courses/` : 코스 목록
- `POST /api/courses/{id}/bulk-import/` : 반/단계/요소 일괄 생성
- `GET /api/stages/{id}/access/` : 단계 접근 가능 여부
- `POST /api/stages/{id}/start/` : 단계 시작
- `POST /api/stages/{id}/complete/` : 완료 처리
- `POST /api/cohorts/{id}/enroll/` : 반 등록
- `POST /api/auth/token/` / `POST /api/auth/token/refresh/` : JWT 인증

## 다음 단계 제안

- 운영자 화면에서 `bulk-import` JSON 입력 편집기 추가
- 랭킹/대회형 이벤트 등 게이미피케이션 고도화
- 단계 콘텐츠(비디오, 퀴즈 채점, 실습 채점) 세부화
- 실시간 커뮤니케이션(채팅) WebSocket 전환
- 관리자 대시보드(진행률/이탈 분석)

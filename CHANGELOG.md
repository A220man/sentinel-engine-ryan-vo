# Changelog

## 1.14.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.13.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.12.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.11.0 — work-in-progress checkpoint

### Added
- `/v1/auth/login` endpoint: OIDC authorization-code flow with PKCE initiation\n  - Generates PKCE code verifier/challenge\n  - Stores verifier in state cookie for CSRF protection\n  - Redirects to Keycloak authorization endpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.10.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.9.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.8.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.7.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.6.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.5.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.4.0 — work-in-progress checkpoint
   ### Added
   - Capability label decay (staleness): stale model capabilities automatically decay to "unknown" after configured time.

Partial code published for continued development. Known issues: STATUS.md.

## 1.3.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.2.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.1.0 — work-in-progress checkpoint

### Added
- Streaming request failover: sequential candidate retry for SSE streaming (was no failover)
- Router `_try_candidates_sequential` method for streaming path
- Tests for rate limiter semaphore behavior and streaming failover

### Changed
- Smart routing feature marked complete: failover, hedging (non-streaming), concurrency limits, failure attribution
- Removed unnecessary blocking acquire checks in router (semaphores always block until available)

### Fixed
- Router now properly handles streaming failover by trying next candidate on upstream error

Partial code published for continued development. Known issues: STATUS.md.



## 1.0.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-10-21

### Added
- FastAPI backend with `/v1/models`, `/v1/chat/completions`, `/v1/platforms`, `/v1/keys`, `/v1/health`, `/v1/stats` endpoints
- SQLite persistence with SQLAlchemy async for models, API keys, request logs, probe logs, rate limit cooldowns
- Basic router with mock provider adapters, per-key concurrency limits, and health filtering
- Proactive model prober skeleton with capability labels: `tool_capable`, `chat_only`, `unavailable`, `unknown`
- React + TypeScript + Vite frontend with model browser, chat interface, and admin panels (platforms, keys, stats, settings)
- Typed API client with axios
- Docker Compose for local development (backend, frontend, Keycloak)
- Comprehensive test suite: 26 backend pytest tests passing, 6 frontend vitest tests passing
- README with install/run/test steps, architecture diagram, API reference, configuration table

### Fixed
- Fixed TypeScript build errors in frontend components (ModelList, Sidebar)
- Fixed API key type definitions to include platform relation
- Fixed test setup global ResizeObserver mock

### Security
- Demo mode binds to localhost only; refuses production startup without explicit override
- Keys encrypted at rest using Fernet (ENCRYPTION_KEY env)
- CORS restricted to configured origins
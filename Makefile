.PHONY: up down restart logs ps validate demo-incident-on demo-incident-off test-services

up:
	docker compose up -d --build

down:
	docker compose down

destroy:
	docker compose down -v

restart:
	docker compose restart

logs:
	docker compose logs -f

ps:
	docker compose ps

validate:
	./scripts/validate-configs.sh

demo-incident-on:
	./demo-scenarios/incident-01-slow-postgres-query/trigger.sh on

demo-incident-off:
	./demo-scenarios/incident-01-slow-postgres-query/trigger.sh off

test-services:
	cd services/api-gateway && npm test --if-present
	cd services/product-service && OTEL_SDK_DISABLED=true python3 -m pytest ../../tests/services/product-service -v

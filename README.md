# Botanical Garden Database

Django 5.2 web application for a university botanic garden: living plant collection, seed harvests, and annual Index Seminum editions (DOCX/PDF).

- Czech-default, English-selectable interface; Django ORM, sessions, CSRF
- SQLite for development and small deployments, PostgreSQL (`APP_ENV=prod`) for managed databases
- Docker Compose deployment with a persistent data volume and health check

The application source, deployment guide, and database tooling live in [`source/`](source/README.md).

# Soft Delete for Notes

## Overview

Notes are now soft-deleted instead of being removed immediately. Deleted notes move to the trash, where users can restore them or permanently delete them.

A nullable `deleted_at` column stores the deletion timestamp. Active notes have `deleted_at = NULL`.

## API Endpoints

| Method | Endpoint                | Description               |
| ------ | ----------------------- | ------------------------- |
| GET    | `/notes`                | List active notes         |
| DELETE | `/notes/{id}`           | Move note to trash        |
| GET    | `/notes/trash`          | View trashed notes        |
| POST   | `/notes/{id}/restore`   | Restore a note            |
| DELETE | `/notes/{id}/permanent` | Permanently delete a note |
| DELETE | `/notes/trash`          | Empty trash               |

Existing GET and PATCH endpoints only work with active notes.

## Implementation

- Soft delete and restore logic is handled in `app/services/note_service.py`.
- Deleted notes are filtered from normal note queries.
- Trash is scoped to the logged-in user.
- Restore and permanent deletion check note ownership.
- `deleted_at` is indexed and managed through an Alembic migration.

**Relationship note:** `User.notes` and `Tag.notes` may still include soft-deleted notes when accessed directly. Active-note filtering is handled by the service methods.

## Migration

```bash
uv run alembic upgrade head
```

## Tests

Tests use a separate MySQL database named `notes_test`.

Run them using:

```bash
uv run pytest -v
```

The test suite covers note creation, soft deletion, trash, restoration, permanent deletion, error responses and user ownership.

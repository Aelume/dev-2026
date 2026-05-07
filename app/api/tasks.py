from typing import Annotated

import psycopg
from fastapi import APIRouter, Depends, HTTPException, Path, status

from app import crud
from app.db import get_connection
from app.schemas import TaskCreate, TaskListResponse, TaskRead, TaskStatusUpdate


router = APIRouter(prefix="/tasks", tags=["tasks"])


def _to_task_read(task: object) -> TaskRead:
    return TaskRead.model_validate(task)


@router.get("", response_model=TaskListResponse)
def get_tasks(
    connection: psycopg.Connection = Depends(get_connection),
) -> TaskListResponse:
    tasks = crud.list_tasks(connection)
    return TaskListResponse(tasks=[_to_task_read(task) for task in tasks])


@router.post("", response_model=TaskRead, status_code=status.HTTP_201_CREATED)
def create_task(
    payload: TaskCreate,
    connection: psycopg.Connection = Depends(get_connection),
) -> TaskRead:
    task = crud.create_task(
        connection,
        title=payload.title,
        description=payload.description,
    )
    return _to_task_read(task)


@router.patch("/{task_id}/status", response_model=TaskRead)
def update_task_status(
    task_id: Annotated[int, Path(ge=1)],
    payload: TaskStatusUpdate,
    connection: psycopg.Connection = Depends(get_connection),
) -> TaskRead:
    task = crud.update_task_status(
        connection, task_id=task_id, status=payload.status.value
    )
    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Task not found"
        )

    return _to_task_read(task)

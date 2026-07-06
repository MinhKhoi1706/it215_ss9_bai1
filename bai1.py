from fastapi import FastAPI, HTTPException, Request, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from datetime import datetime
from fastapi.exceptions import RequestValidationError

app = FastAPI()

tasks_db = [
    {
        "id": 1,
        "title": "Thiet ke database Shop AI",
        "description": "Xay dung bang va toi uu index",
        "assignee": "QuyDev",
        "priority": 1,
        "status": "todo",
        "created_at": "2026-07-01T09:00:00Z"
    },
    {
        "id": 2,
        "title": "Code bo API Authen",
        "description": "Trien khai filter verify JWT token",
        "assignee": "FixerQ",
        "priority": 2,
        "status": "done",
        "created_at": "2026-07-01T10:00:00Z"
    }
]

VALID_STATUS = [
    "todo",
    "in_progress",
    "done"
]


def now():
    return datetime.utcnow().isoformat() + "Z"


class TaskCreateSchema(BaseModel):
    title: str = Field(min_length=3, max_length=100)
    description: str = Field(min_length=1)
    assignee: str = Field(min_length=1, strip_whitespace=True)
    priority: int = Field(ge=1, le=5)


class TaskStatusUpdateSchema(BaseModel):
    status: str


def response(
    status_code: int,
    message: str,
    data,
    error,
    path: str
):
    return {
        "statusCode": status_code,
        "message": message,
        "data": data,
        "error": error,
        "timestamp": now(),
        "path": path
    }


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content=response(
            500,
            "Lỗi hệ thống!",
            None,
            "ERR-500: Internal Server Error.",
            request.url.path
        )
    )
    
@app.get("/tasks", status_code=status.HTTP_200_OK)
def get_all_tasks(status: str | None = None):
    data = tasks_db

    if status is not None:
        data = [task for task in tasks_db if task["status"] == status]

    return response(
        200,
        "Lấy danh sách công việc thành công!",
        data,
        None,
        "/tasks"
    )


@app.post("/tasks", status_code=status.HTTP_201_CREATED)
def create_task(task_in: TaskCreateSchema):

    for task in tasks_db:
        if task["title"] == task_in.title:
            raise HTTPException(
                status_code=400,
                detail="ERR-TASK-01: Task conflict: Title field duplicates an existing record."
            )

    new_task = {
        "id": max([task["id"] for task in tasks_db], default=0) + 1,
        "title": task_in.title,
        "description": task_in.description,
        "assignee": task_in.assignee,
        "priority": task_in.priority,
        "status": "todo",
        "created_at": now()
    }

    tasks_db.append(new_task)

    return response(
        201,
        "Khởi tạo công việc mới thành công!",
        new_task,
        None,
        "/tasks"
    )

@app.put("/tasks/{task_id}", status_code=status.HTTP_200_OK)
def update_task_status(
    task_id: int,
    status_in: TaskStatusUpdateSchema
):

    task_found = None

    for task in tasks_db:
        if task["id"] == task_id:
            task_found = task
            break

    if task_found is None:
        raise HTTPException(
            status_code=404,
            detail="ERR-TASK-03: Task not found."
        )

    if task_found["status"] == "done":
        raise HTTPException(
            status_code=400,
            detail="ERR-TASK-04: Completed task cannot be updated."
        )

    if status_in.status not in VALID_STATUS:
        raise HTTPException(
            status_code=400,
            detail="Invalid task status."
        )

    task_found["status"] = status_in.status

    return response(
        200,
        "Cập nhật tiến độ công việc thành công!",
        task_found,
        None,
        f"/tasks/{task_id}"
    )
    
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):

    message = str(exc.detail)
    error = None

    if "ERR-" in message:
        error = message

        if "ERR-TASK-01" in message:
            message = "Lỗi: Tiêu đề công việc này đã tồn tại trong nhóm!"

        elif "ERR-TASK-03" in message:
            message = "Không tìm thấy công việc."

        elif "ERR-TASK-04" in message:
            message = "Không thể cập nhật công việc đã hoàn thành."

    else:
        error = message

    return JSONResponse(
        status_code=exc.status_code,
        content=response(
            exc.status_code,
            message,
            None,
            error,
            request.url.path
        )
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):

    return JSONResponse(
        status_code=422,
        content=response(
            422,
            "Lỗi: Dữ liệu đầu vào không hợp lệ hoặc sai định dạng quy định!",
            None,
            "ERR-VAL-422: Validation error at Request Body fields constraint layout.",
            request.url.path
        )
    )


def calculate_team_metrics():

    total_tasks = len(tasks_db)

    completed_tasks = 0

    for task in tasks_db:
        if task["status"] == "done":
            completed_tasks += 1

    if total_tasks == 0:
        completion_rate_percentage = 0
    else:
        completion_rate_percentage = round(
            completed_tasks / total_tasks * 100,
            2
        )

    return (
        total_tasks,
        completed_tasks,
        completion_rate_percentage
    )


@app.get("/tasks/analytics/dashboard", status_code=status.HTTP_200_OK)
def get_dashboard_analytics():

    total_tasks, completed_tasks, completion_rate_percentage = calculate_team_metrics()

    data = {
        "total_tasks": total_tasks,
        "completed_tasks": completed_tasks,
        "completion_rate_percentage": completion_rate_percentage
    }

    return response(
        200,
        "Lấy số liệu thống kê hiệu suất nhóm thành công!",
        data,
        None,
        "/tasks/analytics/dashboard"
    )
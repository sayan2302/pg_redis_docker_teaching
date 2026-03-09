from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import engine, get_db, Base
from app.models import Todo
from app.schemas import TodoCreate, TodoUpdate, TodoResponse
from app.cache import get_cached_todo, set_cached_todo, delete_cached_todo

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Todo API")


@app.post("/todos", response_model=TodoResponse, status_code=201)
def create_todo(todo: TodoCreate, db: Session = Depends(get_db)):
    db_todo = Todo(
        title=todo.title,
        description=todo.description,
        completed=todo.completed,
    )
    db.add(db_todo)
    db.commit()
    db.refresh(db_todo)
    return db_todo


@app.get("/todos", response_model=list[TodoResponse])
def list_todos(db: Session = Depends(get_db)):
    return db.query(Todo).all()


@app.get("/todos/{todo_id}", response_model=TodoResponse)
def get_todo(todo_id: int, db: Session = Depends(get_db)):
    # Step 1: Check the sticky note (Redis)
    cached = get_cached_todo(todo_id)
    if cached:
        print(f"CACHE HIT for todo {todo_id}")
        return cached

    # Step 2: Cache miss — go to the filing cabinet (PostgreSQL)
    print(f"CACHE MISS for todo {todo_id}")
    todo = db.query(Todo).filter(Todo.id == todo_id).first()
    if not todo:
        raise HTTPException(status_code=404, detail="Todo not found")

    # Step 3: Jot it on the sticky note for next time
    todo_dict = TodoResponse.model_validate(todo).model_dump()
    set_cached_todo(todo_id, todo_dict)

    return todo


@app.put("/todos/{todo_id}", response_model=TodoResponse)
def update_todo(todo_id: int, todo_update: TodoUpdate, db: Session = Depends(get_db)):
    todo = db.query(Todo).filter(Todo.id == todo_id).first()
    if not todo:
        raise HTTPException(status_code=404, detail="Todo not found")

    if todo_update.title is not None:
        todo.title = todo_update.title
    if todo_update.description is not None:
        todo.description = todo_update.description
    if todo_update.completed is not None:
        todo.completed = todo_update.completed

    db.commit()
    db.refresh(todo)

    # Rip the old sticky note — cached version is now outdated
    delete_cached_todo(todo_id)

    return todo


@app.delete("/todos/{todo_id}", status_code=204)
def delete_todo(todo_id: int, db: Session = Depends(get_db)):
    todo = db.query(Todo).filter(Todo.id == todo_id).first()
    if not todo:
        raise HTTPException(status_code=404, detail="Todo not found")
    db.delete(todo)
    db.commit()

    # Rip the sticky note — this todo no longer exists
    delete_cached_todo(todo_id)



from enum import Enum   
from fastapi.responses import JSONResponse
from fastapi import FastAPI, HTTPException,Path,Query
from pydantic import BaseModel, Field
from typing import List, Optional,Annotated
import json

from fastapi.middleware.cors import CORSMiddleware




# ==================================================
# App initialization
# ==================================================
app = FastAPI(title="Employee Directory API")   


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow access from your HTML page
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==================================================
# Pydantic models
# ==================================================


class Employee(BaseModel):
    id:Annotated[str, Field(..., description='ID of the employee', example= ['E001'])]
    name: Annotated[str,Field(...,description='Name of the employee', example="Alice Johnson")]
    age:Annotated[int , Field(...,description='Age of the employee', gt=20, lt=60, example=28)]
    department:Annotated[str,Field(...,description='Department of the employee ', example="HR")]
    position:Annotated[str , Field(..., example="Recruiter")]
    salary:Annotated[float, Field(...,  example=60000)]
    

class EmployeeUpdate(BaseModel):
    name: Optional[str]
    age: Optional[int]
    department: Optional[str]
    position: Optional[str]
    salary: Optional[float]

# ======================================
# ENUMS for Dropdowns in Swagger UI
# ======================================
class Department(str, Enum):
    HR = "HR"
    IT = "IT"
    MARKETING = "Marketing"
    FINANCE = "Finance"
    Design= "Design"


#     
#Utility functions
#   

def load_data():
    with open("data.json","r") as f:
        data=json.load(f)
    return data



def save_data(data):
    with open('data.json', 'w') as f:
        json.dump(data, f)

# ==================================================
# Basic routes
# ==================================================


@app.get('/')
def intro():
    return {'mesage':'Employee Directory API of ALI & SAKEENA CO.'}

@app.get("/about")
def about():
    return {"mesage":"employee directory to manage employees efficiently"}

# ==================================================
# Search route 
# ==================================================

@app.get("/employees/search")
def search_employees(
    name: str | None = Query(None, description="Search by name (partial match)", example="Ali"),
    department: Department | None = Query(None, description="Filter by department"),
    min_age: int | None = Query(None, description="Minimum age filter", example=25),
    max_age: int | None = Query(None, description="Maximum age filter", example=50),
    min_salary: float | None = Query(None, description="Minimum salary filter", example=40000),
    max_salary: float | None = Query(None, description="Maximum salary filter", example=90000)
):
    data = load_data()  # dict of employees (e.g. {"E001": {...}, "E002": {...}})

    # Convert dict to list
    employees = []
    for emp_id, emp_info in data.items():
        emp_info["id"] = emp_id
        employees.append(emp_info)

    # Apply filters dynamically
    results = []
    for emp in employees:
        if name and name.lower() not in emp.get("name", "").lower():
            continue
        if department and department.lower() != emp.get("department", "").lower():
            continue
        if min_age and emp.get("age", 0) < min_age:
            continue
        if max_age and emp.get("age", 0) > max_age:
            continue
        if min_salary and emp.get("salary", 0) < min_salary:
            continue
        if max_salary and emp.get("salary", 0) > max_salary:
            continue

        results.append(emp)

    if not results:
        raise HTTPException(status_code=404, detail="No employees found matching the given criteria")

    return results

# ==================================================
# Sorting route
# ==================================================

@app.get("/view/sort")
def sort_employees(
    sort_by: str = Query("name", description="Field to sort by (e.g., name, department,  salary)"),
    order: str = Query("asc", description="Sorting order: 'asc' or 'desc'")
):
    data = load_data()  # this is a dict of employee_id: details
    employees = []

    # Convert dict to list of dicts for sorting
    for emp_id, emp_data in data.items():
        emp_data["id"] = emp_id
        employees.append(emp_data)

    # Validate sort_by field
    if not employees:
        raise HTTPException(status_code=404, detail="No employees found")

    if sort_by not in employees[0]:
        raise HTTPException(status_code=400, detail=f"Cannot sort by '{sort_by}' — field does not exist")

    # Sort employees list
    reverse = order.lower() == "desc"
    employees.sort(key=lambda emp: emp.get(sort_by, ""), reverse=reverse)

    return employees


# ==================================================
# View all employees
# ==================================================

@app.get("/view")
def view():
    data=load_data()
    return data

# ==================================================
# View single employee 
# ==================================================

@app.get("/employees/{id}")
def view_employee_by_id(id:str=Path(...,description= "search by employee's Id",example="E001" )):
    data=load_data()

    for emp_key,emp_info in data.items():
        if emp_info.get("id")==id:
            return emp_info
    # if id in data:
    #     return data[id]
    raise HTTPException(status_code=404, detail="Employee not found")

# ==================================================
# Create new employee
# ================================================== 


@app.post('/create')
def create_employee(employee: Employee):
    #load existing data
    data=load_data()
    for emp in data.values():
        if emp.get("id")==employee.id:
            raise HTTPException(status_code=400, detail='Employee already exists')
        
      # Create a new employee key dynamically
    new_key = f"employee{len(data) + 1}"
    data[new_key] = employee.model_dump()

    save_data(data)

    return JSONResponse(status_code=201, content={'message': 'Employee created successfully'})
  
    save_data(data)

    return JSONResponse(stautus_code=201, content={'message':'Employee created sucessfully'})



# ==================================================
# Update employee
# ==================================================    


@app.put("/edit/{employee_id}")
def update_employee(employee_id:str,employee_update :EmployeeUpdate):
    data=load_data()
    if not isinstance(data,dict):

        raise HTTPException(status_code=500, detail="Invalid data format in JSON file")

    # ✅ Find the correct employee by ID (inside values)
    target_key = None
    for key, emp in data.items():
        if emp.get("id") == employee_id:
            target_key = key
            break

    if not target_key:
        raise HTTPException(status_code=404, detail="Employee not found")

    # ✅ Apply updates
    existing_employee = data[target_key]
    updated_fields = employee_update.model_dump(exclude_unset=True)

    existing_employee.update(updated_fields)
    data[target_key] = existing_employee

    # ✅ Save back to file
    save_data(data)

    return JSONResponse(status_code=200, content={"message": "Employee updated successfully"})


# ==================================================
# Delete employee
# ==================================================

@app.delete('/delete/{employee_id}')
def del_employee(employee_id:str):
    data=load_data()
        # ✅ Ensure data is valid
    if not isinstance(data, dict):
        raise HTTPException(status_code=500, detail="Invalid data format in JSON file")

    # ✅ Find the key that matches the given ID
    target_key = None
    for key, emp in data.items():
        if emp.get("id") == employee_id:
            target_key = key
            break

    if not target_key:
        raise HTTPException(status_code=404, detail="Employee not found")

    # ✅ Delete the employee
    del data[target_key]
    save_data(data)

    return {"message": f"Employee {employee_id} deleted successfully"}
 
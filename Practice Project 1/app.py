from fastapi import FastAPI, HTTPException, Path as FastAPIPath, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, computed_field
from typing import Annotated, Literal,Optional
import json

app = FastAPI()


class Patient(BaseModel):
    id: Annotated[
        str,
        Field(..., description="ID of the patient", examples=["P001"])
    ]
    name: Annotated[str, Field(..., description="Name of the patient")]
    city: Annotated[str, Field(..., description="City of the patient")]
    age: Annotated[
        int,
        Field(..., gt=0, lt=100, description="Age of the patient")
    ]
    gender: Annotated[
        Literal["male", "female", "others"],
        Field(..., description="Gender of the patient")
    ]
    height: Annotated[
        float,
        Field(..., gt=0, description="Height of the patient in metres")
    ]
    weight: Annotated[
        float,
        Field(..., gt=0, description="Weight of the patient in kilograms")
    ]

    @computed_field
    @property
    def bmi(self) -> float:
        return round(self.weight / (self.height ** 2), 2)

    @computed_field
    @property
    def verdict(self) -> str:
        if self.bmi < 18.5:
            return "UnderWeight"
        elif self.bmi < 25:
            return "Normal"
        elif self.bmi < 30:
            return "Overweight"
        else:
            return "Obese"


def load_data():
    with open("patients.json", "r") as f:
        data = json.load(f)
    return data


def save_data(data):
    with open("patients.json", "w") as f:
        json.dump(data, f, indent=4)


@app.get("/view")
def view():
    data = load_data()
    return data


@app.get("/patient/{patient_id}")
def view_patient(
    patient_id: str = FastAPIPath(
        ...,
        description="ID of the patient in the DB",
        example="P001"
    )
):
    data = load_data()

    if patient_id in data:
        return data[patient_id]

    raise HTTPException(status_code=404, detail="Patient not found")


@app.get("/sort")
def sort_patient(
    sort_by: str = Query(
        ...,
        description="Sort on the basis of height, weight or BMI"
    ),
    order: str = Query(
        "asc",
        description="Sort in ascending or descending order"
    )
):
    valid_fields = ["weight", "height", "bmi"]

    if sort_by not in valid_fields:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid field. Select from {valid_fields}"
        )

    valid_orders = ["asc", "desc"]

    if order not in valid_orders:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid order. Select from {valid_orders}"
        )

    data = load_data()
    reverse_order = order == "desc"

    sorted_data = sorted(
        data.values(),
        key=lambda x: x.get(sort_by, 0),
        reverse=reverse_order
    )

    return sorted_data


@app.post("/create", status_code=201)
def create_patient(patient: Patient):
    data = load_data()

    if patient.id in data:
        raise HTTPException(
            status_code=400,
            detail="Patient already exists"
        )

    data[patient.id] = patient.model_dump(exclude=["id"])
    save_data(data)

    return JSONResponse(
        content={"message": "Patient created successfully"},
        status_code=201
    )

class patient_update(BaseModel):
    name: Annotated[Optional[str], Field(default=None)]
    city: Annotated[Optional[str], Field(default=None)]
    age: Annotated[Optional[int], Field(default=None, gt=0)]
    gender: Annotated[Optional[Literal['male', 'female']], Field(default=None)]
    height: Annotated[Optional[float], Field(default=None, gt=0)]
    weight: Annotated[Optional[float], Field(default=None, gt=0)]

@app.put('/edit/{patient_id}')
def patient_update(patient_id:str , patient_update:patient_update):
    data=load_data()

    if patient_id not in data:
        raise HTTPException(400,'Patient ID not existss')

    existing_patient=data[patient_id]

    updated_patient_info =patient_update.model_dump(exclude_unset=True)

    for key,value in updated_patient_info.values():
        existing_patient[key]=value


    existing_patient['id']=patient_id
    patien_pydantic_obj=Patient(**existing_patient)
    
    existing_patient=patien_pydantic_obj.model_dump(exclude='id')


    data[patient_id]=existing_patient

    save_data(data)

    return JSONResponse({'message':'patient updated'})


@app.delete('/delete/{patient_id}')
def delete_patient(patient_id:str):

    data=load_data()

    if patient_id not in data:
        raise HTTPException(404,'Patient not exists')

    del data[patient_id]

    save_data(data)

    return JSONResponse(status_code=200,content={'message':'patient deleted'})
    
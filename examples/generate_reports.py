"""Crea cuatro reportes de demostración con datos ficticios."""
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw

from testtrace.reports import export
from testtrace.storage import Store, read_json, resources

output = Path(__file__).resolve().parent / "TestTrace-reports"
output.mkdir(parents=True, exist_ok=True)


def image(title):
    def save(path, monitor):
        picture = Image.new("RGB", (1100, 620), "#f2f5f8")
        draw = ImageDraw.Draw(picture)
        draw.rectangle((30, 30, 1070, 590), fill="white", outline="#16365b", width=4)
        draw.text((70, 70), "SISTEMA FICTICIO DE RENOVACIONES", fill="#16365b")
        draw.text((70, 150), title, fill="#202020")
        draw.rectangle((70, 225, 900, 285), outline="#507090", width=2)
        draw.text((90, 245), "Poliza: DEMO-001   |   Cliente: Persona de ejemplo", fill="#202020")
        draw.rectangle((70, 360, 250, 410), fill="#16365b")
        draw.text((110, 378), "Confirmar", fill="white")
        picture.save(path)
    return save


with TemporaryDirectory() as temporary:
    root = Path(temporary)
    profile = read_json(resources() / "config.example.json")
    profile.update(project="Demo", system="Renovaciones ficticias", environment="QA",
                   build="demo-1", executor="Tester ficticio", evidence_dir=str(root / "evidencias"))
    store = Store(root / "estado")
    store.start("case", "Renovacion de poliza", profile)
    first = store.capture("Se muestran los datos de renovacion.", grabber=image("Datos de renovacion"))
    error = store.capture("El sistema indica un error al confirmar.", finding=True,
                          grabber=image("ERROR FICTICIO: No fue posible confirmar"))
    finding = store.get()[1]["findings"][0]
    defect = store.create_defect(finding["id"], [first["id"], error["id"]],
                                 "Error al confirmar renovacion", "La renovacion se confirma.",
                                 "Se muestra un error.", "Alta", "Alta")
    case_folder, case = store.finish("Fallado")
    defect_folder, defect = store.get(defect["id"])
    for folder, session, prefix in ((case_folder, case, "caso-renovacion"), (defect_folder, defect, "defecto-renovacion")):
        for path in export(folder, session, "both"):
            (output / f"{prefix}{path.suffix}").write_bytes(path.read_bytes())

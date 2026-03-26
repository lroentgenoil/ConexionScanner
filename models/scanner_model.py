import twain
import time
from PIL import Image
from io import BytesIO
from pyzbar.pyzbar import decode
import tempfile
import base64
import os
from reportlab.pdfgen import canvas


class ScannerModel:

    # ========================= UTILIDADES =========================

    def _buscar_fuente_disponible(self, sm):
        fuentes = sm.GetSourceList()
        for fuente in fuentes:
            try:
                return sm.OpenSource(fuente)
            except:
                pass  # Intenta la siguiente
        return None

    def _guardar_imagenes_como_pdf(self, imagenes, archivo_pdf):
        c = canvas.Canvas(archivo_pdf)
        for img_path in imagenes:
            img = Image.open(img_path)
            width, height = img.size
            c.setPageSize((width, height))
            c.drawImage(img_path, 0, 0, width=width, height=height)
            c.showPage()
        c.save()

    def _leer_codigos(self, img):
        codigos_de_barra = decode(img)
        codigos = {}
        for cod in codigos_de_barra:
            tipo = cod.type
            valor = cod.data.decode("utf-8")
            if tipo == "QRCODE":
                codigos["QRCODE"] = valor
            elif tipo in ["CODE39", "CODE128"]:
                codigos["CODBAR"] = valor
        return codigos

    # ========================= PROCESO DE SCAN =========================

    def scan_document(self):
        try:
            sm = twain.SourceManager(0)
            source = self._buscar_fuente_disponible(sm)

            if not source:
                return {"error": "No se encontró ningún escáner disponible."}

            source.RequestAcquire(0, 1)

            imagenes_temp = []
            codigos_list = []

            with tempfile.TemporaryDirectory() as temp_dir:
                pagina = 0

                while True:
                    rv = None
                    while rv is None:
                        try:
                            rv = source.XferImageNatively()
                        except twain.exceptions.SequenceError:
                            time.sleep(0.05)

                    (handle, count) = rv
                    img = Image.open(BytesIO(twain.dib_to_bm_file(handle)))

                    pagina += 1
                    ruta = os.path.join(temp_dir, f"page_{pagina}.jpg")
                    img.save(ruta, format="JPEG")
                    imagenes_temp.append(ruta)

                    codigos = {"pagina": pagina}
                    codigos.update(self._leer_codigos(img))
                    codigos_list.append(codigos)

                    twain.GlobalFree(handle)
                    if count == 0:
                        break

                pdf_path = os.path.join(temp_dir, "documento.pdf")
                self._guardar_imagenes_como_pdf(imagenes_temp, pdf_path)

                with open(pdf_path, "rb") as pdf:
                    pdf_b64 = base64.b64encode(pdf.read()).decode("utf-8")

            source.close()
            sm.destroy()

            return {
                "pdf": pdf_b64,
                "codigos": codigos_list
            }

        except Exception as e:
            return {"error": str(e)}

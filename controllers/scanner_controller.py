from pdf2image import convert_from_path
from models.scanner_model import ScannerModel
from pyzbar.pyzbar import decode
import tempfile
import base64
import sys
import os

class ScannerController:

    def __init__(self, sio):
        self.sio = sio            # Socket IO server
        self.model = ScannerModel()  # Model TWAIN

    # Evento que viene desde WebSocket para escanear
    def scan_request(self, sid=None, data=None):
        print("Solicitud de digitalización recibida...")

        result = self.model.scan_document()

        # Si hay error lo enviamos al cliente
        if "error" in result:
            print("Error durante el escaneo:", result["error"])
            try:
                self.sio.emit("error", result["error"], to=sid)
            except:
                self.sio.emit("error", result["error"])
            return

        # Enviar PDF + códigos a cliente
        print("Escaneo completado, enviando datos...")
        self.sio.emit("respuesta_archivo", result, to=sid)

    # Evento desde botón "Probar Scanner" en la UI
    def test_scan(self):
        pages = convert_from_path(os.path.join(os.path.abspath("."), "PDF_Prueba.pdf"), 300)

        imagenes_temp = []
        codigos_list = []

        with tempfile.TemporaryDirectory() as temp_dir:
            for i, page in enumerate(pages):
                img_path = os.path.join(temp_dir, f"page_{i+1}.jpg")

                page.save(img_path, "JPEG")
                imagenes_temp.append(img_path)
                codigos = {"pagina": i+1}
                codigos.update(self.model._leer_codigos(page))
                codigos_list.append(codigos)
    
            pdf_path = os.path.join(temp_dir, "documento.pdf")
            self.model._guardar_imagenes_como_pdf(imagenes_temp, pdf_path)

            with open(pdf_path, "rb") as pdf:
                pdf_b64 = base64.b64encode(pdf.read()).decode("utf-8")

        return {
            "pdf": pdf_b64,
            "codigos": codigos_list
        }
        
            
            

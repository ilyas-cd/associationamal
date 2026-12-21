from pypdf import PdfWriter
import pathlib, sys
d=pathlib.Path(__file__).parent
w=PdfWriter()
for f in ["_cover.pdf","_body.pdf"]: w.append(str(d/f))
out=d/("Rapport_Caravane_Medicale_Berkane_Createurs_d_espoir.pdf" if len(sys.argv)>1 and sys.argv[1]=="fr" else "تقرير_القافلة_الطبية_بركان_جمعية_صناع_الأمل.pdf")
w.write(str(out)); (d/"_cover.pdf").unlink(); (d/"_body.pdf").unlink(); print(out.name)

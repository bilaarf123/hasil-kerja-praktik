import qrcode
import os

qr_data = "OFFICE_123"
qr = qrcode.QRCode(version=1, box_size=10, border=5)
qr.add_data(qr_data)
qr.make(fit=True)

img = qr.make_image(fill_color="black", back_color="white")
output_path = os.path.join(os.getcwd(), "static", "office_qr.png")
img.save(output_path)
print(f"QR Code saved to {output_path}")

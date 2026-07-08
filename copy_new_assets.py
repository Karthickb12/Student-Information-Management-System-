import os
import shutil

src_dir = r"C:\Users\Karthick\.gemini\antigravity-ide\brain\282818ef-dc05-4c03-bd13-b65522a57943"
dst_dir = r"c:\Users\Karthick\studentproject\studentapp\static\studentapp\images"

os.makedirs(dst_dir, exist_ok=True)

# Copy the high-res left background illustration
shutil.copy(os.path.join(src_dir, "media__1782879763867.jpg"), os.path.join(dst_dir, "login_left_bg.jpg"))

print("New login artwork copied successfully!")

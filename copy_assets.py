import os
import shutil

src_dir = r"C:\Users\Karthick\.gemini\antigravity-ide\brain\282818ef-dc05-4c03-bd13-b65522a57943"
dst_dir = r"c:\Users\Karthick\studentproject\studentapp\static\studentapp\images"

os.makedirs(dst_dir, exist_ok=True)

# Copy illustration
shutil.copy(os.path.join(src_dir, "school_login_illustration_1782503868862.png"), os.path.join(dst_dir, "school_illustration.png"))

# Copy character
shutil.copy(os.path.join(src_dir, "character_pointing_1782503886523.png"), os.path.join(dst_dir, "character_pointing.png"))

print("Assets copied successfully!")

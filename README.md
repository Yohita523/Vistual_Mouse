# Visual Mouse Hand Gesture Controller
## โปรแกรมควบคุมเมาส์ด้วยท่าทางมือผ่านกล้อง Webcam โดยใช้ MediaPipe Hands ตรวจจับตำแหน่งมือแบบเรียลไทม์ แล้วแปลงเป็นคำสั่งเมาส์/คีย์ลัดบน Windows

### คุณสมบัติหลัก
- ควบคุมเคอร์เซอร์ด้วยการขยับมือ
- คลิกซ้าย, คลิกขวา, ลาก
- Scroll ขึ้น, Scroll ลง
- Pause/Resume โปรแกรมด้วยท่ามือซ้าย
- Screenshot

### โครงสร้างไฟล์

    Visual_Mouse/
    ├─ main.py                 
    ├─ gesture_controller.py   
    ├─ cursor_mode.py       
    ├─ gesture_modes.py
    ├─ gesture_utils.py    
    └─ requirements.txt 

### ติดตั้งและรัน
**1) สร้าง Virtual Environment**

    py -m venv .venv
    .venv\Scripts\activate

**2) ติดตั้งไลบรารี**

    pip install -r requirements.txt

**3) รันโปรแกรม**

    py main.py

**ตัวเลือกการรัน (Arguments)**

    py main.py --camera 0       :: เลือกกล้อง (default=0)
    py main.py --debug          :: เปิด debug mode (แสดง help ตอนเริ่ม)
    py main.py --no-preview     :: รันแบบไม่เปิดหน้าจอ preview

**คีย์บอร์ดระหว่างรัน**
> - h = แสดง help
> - v = เปิด/ปิด preview
> - q หรือ ESC = ออก

<hr>

## คู่มือการใช้งาน Visual Mouse
**TH**
![Visual Mouse Mannual TH](/Mannual/TH_Mannual.png)

**EN**
![Visual Mouse Mannual TH](/Mannual/EN_Mannual.png)

### การปรับค่าความไว/Threshold
**แก้ใน gesture_modes.py**
> - TOUCH_THRESHOLD : ระยะที่ถือว่า “แตะนิ้ว”
> - CLICK_THRESHOLD : ระยะ pinch สำหรับคลิกซ้าย
> - DRAG_THRESHOLD_TIME : เวลากดค้างก่อนเข้าโหมดลาก
> - MOVEMENT_GAIN : ความไวการเลื่อนเมาส์
> - CONTROL_BOX : พื้นที่ควบคุม


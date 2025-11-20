from proxmoxer import ProxmoxAPI

def proxmox_connection():
    return ProxmoxAPI(
        host="192.168.0.10",
        user="root@pam",
        password="YOUR_PASSWORD",
        verify_ssl=False
    )


from fastapi import FastAPI
from pydantic import BaseModel
from proxmoxer import ProxmoxAPI
import random, time
from database import Members, db_session

app = FastAPI()

class Register(BaseModel):
    email: str
    password: str
    username: str


@app.post("/register")
def register_user(data: Register):
    # DB에 회원 저장
    member = Members(
        email=data.email,
        password=hash_password(data.password),
        username=data.username
    )
    db_session.add(member)
    db_session.commit()

    # Proxmox 연결
    proxmox = proxmox_connection()

    # VM 생성 VMID 자동 생성
    vmid = random.randint(2000, 9999)

    # Windows 템플릿 9000번을 클론한다고 가정
    proxmox.nodes("pve").qemu("9000").clone.post(
        newid=vmid,
        name=data.username,
        full=1,
        storage="local-lvm"
    )

    # 기본 설정 수정
    proxmox.nodes("pve").qemu(vmid).config.post(
        cores=3,
        memory=4096,
        scsi0="local-lvm:32",
        onboot=1
    )

    # members 테이블에 vmid 저장
    member.vmid = vmid
    db_session.commit()

    return {"msg": "회원가입 완료", "vmid": vmid}


@app.get("/console")
def vm_console(user=Depends(auth)):
    vmid = user.vmid
    proxmox = proxmox_connection()

    # Proxmox 콘솔 티켓 발급
    ticket = proxmox.access.ticket.post(
        username="root@pam",
        password="YOUR_PASSWORD"
    )

    token = ticket["ticket"]
    csrf = ticket["CSRFPreventionToken"]

    # noVNC URL 반환
    node = "pve"
    url = (
        f"https://YOUR-PROXMOX:8006/?console=kvm&vmid={vmid}"
        f"&node={node}&authcookie={token}"
        f"&novnc=1"
    )

    return {"console_url": url}


@app.get("/console/view")
def console_page(user=Depends(auth)):
    vmid = user.vmid

    proxmox = proxmox_connection()
    ticket = proxmox.access.ticket.post(
        username="root@pam",
        password="YOUR_PASSWORD"
    )
    token = ticket["ticket"]

    node = "pve"
    vnc_url = (
        f"https://YOUR-PROXMOX:8006/?console=kvm&vmid={vmid}&"
        f"node={node}&authcookie={token}&novnc=1"
    )

    html = f"""
    <html>
    <body style="margin:0;padding:0;">
        <iframe src="{vnc_url}" style="width:100%;height:100vh;border:0;"></iframe>
    </body>
    </html>
    """
    return HTMLResponse(html)

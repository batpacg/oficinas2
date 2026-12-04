const PIC = "pic.jpg";
const INTMS = 1000;

const pic_tag = document.getElementById("last-pic");

async function update_pic() {
    try {
        const req_res = await fetch(PIC, { method: "HEAD", cache: "no-store" });
        if (!req_res.ok) throw new Error(req_res.status);
 
        let versaoAtual = null;
        const versao = req_res.headers.get("Last-Modified") +
            "|" +
            req_res.headers.get("Content-Length");
 
        if (versao !== versaoAtual) {
            const nova = new Image();
            nova.src = PIC + "?t=" + Date.now();
            await nova.decode();
            pic_tag.src = nova.src;
            versaoAtual = versao;
        }
    } catch (e) {
        console.log(e);
    }
    setTimeout(update_pic, INTMS);
}

update_pic();

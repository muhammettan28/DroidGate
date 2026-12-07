class KangalAlert {
	constructor(type = "alert", baslik = "An error occurred", desc = "", action = [{ class: "gray", metin: "Ok" }]) {

		this.mounted = false;
		this.pen = document.body.appendChild(document.createElement("kg-alert"));

		this.pen.type = type;
		this.div = this.pen.appendChild(document.createElement("div"));
		this.baslik = this.div.appendChild(document.createElement("baslik"));
		this.desc = this.div.appendChild(document.createElement("desc"));
		this.action = this.div.appendChild(document.createElement("action"));
		this.buttons = [];
		setTimeout(() => {
			this.pen.classList.add("acik");
		}, 100)

		this.baslik.innerHTML = baslik;
		this.desc.innerHTML = desc;

		this.promise = new Promise((resolve) => {
			action.forEach((btn, i) => {
				const _btn = document.createElement("button");
				this.buttons.push(_btn);
				if (btn.class) _btn.classList = btn.class;
				_btn.innerHTML = btn.metin;
				this.action.appendChild(_btn);

				_btn.addEventListener("click", () => {
					if (typeof btn.click === "function") {
						btn.click();
					}
					resolve({ index: i, metin: btn.metin  });
					this.kapatici();
				});
			});
		});

		this.mounted = true;

	}

	kapatici() {
		this.pen.classList.remove("acik");
		setTimeout(() => {
			this.pen.remove();
		}, 100);
	}

	//set type(type) {
	//	switch (type) {
	//		case "confirm": {

	//			break;
	//		}
	//		case "prompt": {

	//			break;
	//		}
	//		default: {

	//		}
	//	}
	//}

}

async function alert(metin,desc = ""){
	const podAlert = new KangalAlert(type = "alert", baslik = metin, desc);
	return podAlert.promise;
}

async function confirm(metin, desc = "", action = [{ class: "gray", metin: "Cancel" }, { metin: "Ok" }]){
	const podAlert = new KangalAlert(type = "confirm", baslik = metin, desc, action);
	return podAlert.promise;
}
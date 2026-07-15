const openCurtainButton =
    document.getElementById("openCurtainButton");

const curtainStage =
    document.querySelector(".curtain-stage");

openCurtainButton.addEventListener("click", () => {

    openCurtainButton.disabled = true;

    curtainStage.classList.add("curtains-open");

});
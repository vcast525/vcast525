const button = document.getElementById("enterButton");

button.addEventListener("click", () => {

    document.body.classList.add("fade-out");

    setTimeout(() => {

        window.location.href = "theater.html";

    }, 900);

});
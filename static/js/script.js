function togglePassword(){

    let password=document.getElementById("password");

    let eye=document.getElementById("eye");

    if(password.type==="password"){

        password.type="text";

        eye.className="fa-solid fa-eye-slash";

    }

    else{

        password.type="password";

        eye.className="fa-solid fa-eye";

    }

}
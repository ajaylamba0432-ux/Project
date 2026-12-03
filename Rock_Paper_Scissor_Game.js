console.log("Ajay Yadav");

let name="Ajay Kumar";

document.body.innerHTML += "Sunstone " + name+"<br>";

let user=prompt("Enter your choice: ");
let computer="Paper";
function display(user,computer){    
    if(user===computer){
        return "Draw";
    }
    if(user==="Rock" && computer==="Scissor"){
        return "user";
    }
    if(user==="Paper" && computer==="Rock"){
        return "user";
    }
    if(user==="Scissor" && computer==="Paper"){
        return "user";
    }
    return "Computer";
}
let result=display(user,computer);
// console.log(display(user,computer));
console.log("Winner: "+result);

document.body.innerHTML += "Winner: "+result+"<br>";
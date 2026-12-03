class student{
    constructor(name,roll,marks){
        this.name=name;
        this.roll=roll;
        this.marks=marks;
    }
    display(){
        console.log("Name: "+this.name);
        console.log("Roll: "+this.roll);
        console.log("Marks: "+this.marks);
    }
}
let s1=new student("Ajay Kumar",112,90);
s1.display();
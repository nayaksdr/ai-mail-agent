import React,{useState} from "react";
import axios from "axios"

function SendCampaign(){
    const[emails,setEmails]= useState("")

    const send =() => {
        const list = emails.split(",")
        axios.post("http://localhost:8000/send-campaign", list)
       
    }
    return (
        <div>
            <textarea
            onChange={(e)=> setEmails(e.target.value)}
            placeholder="comma separated emails"/>

            <button onClick={send}>Send Emails</button>
        </div>
    )
}
export default SendCampaign
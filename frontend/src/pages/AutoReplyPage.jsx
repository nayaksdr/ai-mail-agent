import React,{useState} from "react";
import { generateAutoReply } from "../services/aiService";

function AutoReplyPage(){
    
    const [email, setEmail] = useState("");
    const [reply, setReply] = useState("");

    const handleGenerate = async () =>
    {
           const result = await generateAutoReply(email);

    setReply(result);
  };

  return (

    <div>

      <h2>AI Auto Reply</h2>

      <textarea
        value={email}
        onChange={(e) => setEmail(e.target.value)}
        placeholder="Paste email message here"
      />

      <button onClick={handleGenerate}>
        Generate Reply
      </button>

      <h3>AI Reply:</h3>
      <p>{reply}</p>

    </div>

  );

}

export default AutoReplyPage;
import axios from "axios";

export const generateAutoReply = async (message) => {

  const response = await axios.post(
    "http://localhost:8000/ai-auto-reply",
    { message }
  );

  return response.data.reply;

};
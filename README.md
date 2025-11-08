# GptConnectorToGoogleCalendar
Custom GPT to add events, taks and list events from natural language. JUst a GPT that got access to google calendar

#How to Run As Dev in VSCode Or Cursor
1)open a cmd terminal and go to project root
2)scripts\setupvenv.cmd
3)uvicorn calendar_api:app --reload --port 8000
The server will be up and running after that command on local host
Access http://127.0.0.1:8000/docs to verify
4) Tunnelling. If you want your localhosted server to be publicly available(dev testing but from web or phone)
open a cmd
Start a tunnel:  `ngrok http 8000`
This assumes ngrok is installed and firewall and anti virus is not blocking it. if not installed follow steps in ngrok installation guide
5) you will see the ngrok URL, thats your temp base URL. For example: you can enter that as server config in a custom gpt
and test it from phone etc.





#How to install ngrok on your windows machine
`ngrok` lets you share your **localhost** with the **outside world**—instantly and securely.  
It creates a temporary, public HTTPS URL that tunnels back to your local server.
Hels you Expose local APIs for external testing
1)Install ngrok
2)ngrok config add-authtoken <your ngrok auth tokem>  #sign up and they shall give you one
that's it
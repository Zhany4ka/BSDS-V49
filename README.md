# This is a fork from original BSDS by [Crazor](https://github.com/CrazorTheCat)  with a lot less features, it is meant for developement, do not use for production and hosting for others.

Discord link : https://discord.gg/mt4dUxXryh


## How to play BSDS: ##

### Server ###
1: Download the server and extract it.

2: Open terminal on your computer and go to BSDS directory.

3: Type python Core.py and it's done, follow client instructions.

### iOS client ###
1: Download the client and extract it. https://www.mediafire.com/file/gam7nfj9j0w0qo4/BSDSV49.ipa/file

2: go to Payload/Brawl Stars.app/ in your file manager and start a new tab and go to this location in your terminal.

3: In your file manager, you will see ipPatcher.py, open it in any text editor and locate in the first line of the script the patched_ip variable with a string.

4: Change the string to be your ipv4 address of your device you execute the server from.

5: After the ip changed is saved, in your terminal with the client location, execute this following command : python ipPatcher.py

6: Save and compile back to ipa format.

7: Install the client using your favorite app installer and enjoy BSDS.

### Android client ###
1: Download the apk here https://www.mediafire.com/file/lfzi7ofnqgvppa0/project-bsds-v49.apk/file

2: Download an apk editor of your choice

3: Decompile the apk with the apk editor and go to lib/armeabi-v7a/libkagenay.c.so and open the file with a text editor.

4: Edit the `redirectHost` value in that file and set it to the IPv4 address of the machine running the server. Use `127.0.0.1` when the client runs on the same device as the server.

5: To find the server machine's local IPv4 address on Windows, open a command prompt, type `ipconfig` and use the IPv4 address of the active network adapter. Only share that address with devices you trust.

6: Compile the apk with the changes and install it, and enjoy playing bsds brawl!

## Optional Steps [ Android ] ##
1: If you want to change port you could change redirectPort to whatever port you want, keep in mind you have to change port in server too.

2: if you don't want bsds settings you could disable it by setting hideBSDSSettings to true 

![IMG_0693](https://github.com/risporce/BSDS-V49/assets/72312877/f794149f-a9e2-4ab1-9eed-a03754974dc7)

## credits ##
[kagenay](https://github.com/kagenay) Android Client

[S.B#0056](https://github.com/HaccerCat) for his help with crypto and client

[Vitalik](https://github.com/VitalikObject) for his crypto from [OldBrawl](https://github.com/VitalikObject/OldBrawl)

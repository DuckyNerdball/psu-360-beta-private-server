PSU PRIVATE SERVER FOR LINUX
Only the server, for a machine without a screen. The game itself is played on the
players' own PCs, which join with the Game Launcher (Join a server).

1. INSTALL MONO (the server is a .NET program)
     Ubuntu or Debian:  sudo apt install mono-complete

2. UNPACK
     tar xzf psu-server-linux-<version>.tar.gz
     cd psu-server

3. THE GAME FOLDER (wanted, not needed)
   Copy the folders dev, patches and content from the Windows PC's game folder to this
   machine, for example into ~/psu, and write in psu-server.conf:
     game_dir = ~/psu
   Without them the server uses what is built in, leaves out missions that need added
   maps, and joining players get no files from it.

4. START
     ./psu-server.sh check      is everything here?
     ./psu-server.sh start      waits until the server is ready
     ./psu-server.sh status
     ./psu-server.sh log
     ./psu-server.sh stop       writes every save, then stops
     ./psu-server.sh service    start with the machine (systemd)

   ON A MACHINE OF ITS OWN, DAY AND NIGHT (as root; it comes back after a crash)
     cp -r psu-server /opt/ && useradd -m psu && mkdir -p /var/lib/psu-server
     chown psu:psu /var/lib/psu-server && chmod 700 /var/lib/psu-server
     in /opt/psu-server/psu-server.conf:  data_dir = /var/lib/psu-server
     cp /opt/psu-server/psu-server.service /etc/systemd/system/
     cp /opt/psu-server/psu /usr/local/bin/ && chmod 755 /usr/local/bin/psu
     systemctl daemon-reload && systemctl enable --now psu-server
   Then: psu status, psu log, psu start, psu stop, psu restart, psu settings

5. LET FRIENDS IN
   Open these TCP ports in the firewall or router: 36000, 11200, 12020, 12061.
   With ufw:  sudo ufw allow 36000,11200,12020,12061/tcp

PLAYERS AND SETTINGS are in ~/.local/share/PSUPrivateServer (server.ini, accounts, logs).
Players are kept in files there. When a MongoDB answers on this machine they go there
too; another one is named in server.ini:  mongo_uri = mongodb://address:27017
The players of your Windows server are not taken over by themselves.
Back that folder up before you try anything new.

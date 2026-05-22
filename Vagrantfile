Vagrant.configure("2") do |config|
  config.vm.box = "bento/ubuntu-22.04"

  config.vm.hostname = "crud-server"

  # Puerto Flask
  # Desde Windows: http://localhost:5000
  config.vm.network "forwarded_port", guest: 5000, host: 5000

  # Red privada para acceso desde Kali
  # Desde Kali: http://192.168.56.10:5000
  config.vm.network "private_network", ip: "192.168.56.10"

  # Carpeta compartida
  config.vm.synced_folder ".", "/vagrant"

  config.vm.provider "virtualbox" do |vb|
    vb.name = "CRUD Flask Server"
    vb.memory = "1024"
    vb.cpus = 1
  end

  config.vm.provision "shell", inline: <<-SHELL
    echo "Actualizando paquetes..."
    sudo apt-get update -y

    echo "Instalando dependencias..."
    sudo apt-get install -y python3 python3-pip python3-venv sqlite3 rsync curl net-tools -y

    echo "Creando carpeta del proyecto..."
    mkdir -p /home/vagrant/crud_flask

    if [ -d /vagrant/crud_flask ]; then
      echo "Copiando proyecto desde /vagrant/crud_flask..."
      rsync -av --exclude 'venv' --exclude '*.db' --exclude '__pycache__' /vagrant/crud_flask/ /home/vagrant/crud_flask/
    fi

    echo "Creando entorno virtual..."
    cd /home/vagrant/crud_flask
    python3 -m venv venv

    echo "Instalando dependencias Python..."
    if [ -f /vagrant/requirements.txt ]; then
      /home/vagrant/crud_flask/venv/bin/pip install -r /vagrant/requirements.txt
    elif [ -f /vagrant/crud-server/requirements.txt ]; then
      /home/vagrant/crud_flask/venv/bin/pip install -r /vagrant/crud-server/requirements.txt
    else
      /home/vagrant/crud_flask/venv/bin/pip install Flask Flask-WTF Werkzeug
    fi

    echo "Asignando permisos..."
    sudo chown -R vagrant:vagrant /home/vagrant/crud_flask

    if [ -f /home/vagrant/crud_flask/run.sh ]; then
      chmod +x /home/vagrant/crud_flask/run.sh
    fi

    echo "Provisionamiento terminado."
    echo "Para ejecutar el CRUD:"
    echo "cd /home/vagrant/crud_flask"
    echo "./run.sh"
  SHELL
end
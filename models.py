from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

# Inițializăm extensia SQLAlchemy. O vom lega de aplicația noastră în app.py
db = SQLAlchemy()

# Modele pentru platforma de cabinet stomatologic
class Pacient(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nume = db.Column(db.String(100), nullable=False)
    telefon = db.Column(db.String(30), nullable=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    cereri = db.relationship('Cerere', backref='pacient', lazy=True)
    programari = db.relationship('Programare', backref='pacient', lazy=True)

    def __repr__(self):
        return f'<Pacient {self.nume}>'

class Serviciu(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nume = db.Column(db.String(100), unique=True, nullable=False)
    descriere = db.Column(db.String(200), nullable=True)
    cereri = db.relationship('Cerere', backref='serviciu', lazy=True)
    disponibilitati = db.relationship('Disponibilitate', backref='serviciu', lazy=True)
    programari = db.relationship('Programare', backref='serviciu', lazy=True)

    def __repr__(self):
        return f'<Serviciu {self.nume}>'

class Stoc(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nume = db.Column(db.String(120), nullable=False)
    categorie = db.Column(db.String(80), nullable=False)
    cantitate = db.Column(db.Integer, default=0)
    unitate = db.Column(db.String(20), default='buc')

    def __repr__(self):
        return f'<Stoc {self.nume}>'

class Disponibilitate(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    serviciu_id = db.Column(db.Integer, db.ForeignKey('serviciu.id'), nullable=False)
    data_ora = db.Column(db.DateTime, nullable=False)
    durata_minute = db.Column(db.Integer, default=30)
    disponibila = db.Column(db.Boolean, default=True)

    def __repr__(self):
        return f'<Disponibilitate {self.serviciu.nume} {self.data_ora}>'

class Cerere(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    pacient_id = db.Column(db.Integer, db.ForeignKey('pacient.id'), nullable=False)
    serviciu_id = db.Column(db.Integer, db.ForeignKey('serviciu.id'), nullable=False)
    data_preferata = db.Column(db.DateTime, nullable=True)
    mesaj = db.Column(db.String(300), nullable=True)
    status = db.Column(db.String(30), default='în așteptare')
    programare = db.relationship('Programare', backref='cerere', uselist=False)

    def __repr__(self):
        return f'<Cerere {self.id} {self.status}>'

class Programare(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    pacient_id = db.Column(db.Integer, db.ForeignKey('pacient.id'), nullable=False)
    serviciu_id = db.Column(db.Integer, db.ForeignKey('serviciu.id'), nullable=False)
    data_ora = db.Column(db.DateTime, nullable=False)
    status = db.Column(db.String(30), default='confirmată')
    cerere_id = db.Column(db.Integer, db.ForeignKey('cerere.id'), nullable=True)

    def __repr__(self):
        return f'<Programare {self.pacient.nume} {self.data_ora}>'

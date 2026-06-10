import os
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, flash
from models import db, Pacient, Serviciu, Stoc, Disponibilitate, Cerere, Programare

basedir = os.path.abspath(os.path.dirname(__file__))
app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(basedir, 'cabinet_stomatologic.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'cheie-secreta-pentru-cabinet'

db.init_app(app)


def parse_datetime(value):
    if not value:
        return None
    try:
        return datetime.strptime(value, '%Y-%m-%dT%H:%M')
    except ValueError:
        return None


def get_or_create_serviciu(nume, descriere=None):
    nume = nume.strip()
    serviciu = Serviciu.query.filter_by(nume=nume).first()
    if serviciu:
        if descriere:
            serviciu.descriere = descriere.strip()
        return serviciu
    serviciu = Serviciu(nume=nume, descriere=descriere.strip() if descriere else None)
    db.session.add(serviciu)
    db.session.flush()
    return serviciu


def get_or_create_pacient(nume, telefon, email):
    email = email.strip()
    pacient = Pacient.query.filter_by(email=email).first()
    if pacient:
        pacient.nume = nume.strip() or pacient.nume
        pacient.telefon = telefon.strip() or pacient.telefon
        return pacient
    pacient = Pacient(nume=nume.strip(), telefon=telefon.strip(), email=email)
    db.session.add(pacient)
    db.session.flush()
    return pacient


@app.route('/')
def index():
    total_requests = Cerere.query.count()
    pending_requests = Cerere.query.filter_by(status='în așteptare').count()
    total_appointments = Programare.query.count()
    available_slots = Disponibilitate.query.filter_by(disponibila=True).count()
    upcoming = Programare.query.order_by(Programare.data_ora).limit(5).all()
    pending = Cerere.query.filter_by(status='în așteptare').order_by(Cerere.id.desc()).limit(5).all()
    services = Serviciu.query.order_by(Serviciu.nume).all()
    return render_template(
        'dashboard.html',
        total_requests=total_requests,
        pending_requests=pending_requests,
        total_appointments=total_appointments,
        available_slots=available_slots,
        upcoming=upcoming,
        pending=pending,
        services=services,
    )


@app.route('/servicii')
def servicii():
    services = Serviciu.query.order_by(Serviciu.nume).all()
    return render_template('services.html', services=services)


@app.route('/serviciu/adauga', methods=['GET', 'POST'])
def adauga_serviciu():
    if request.method == 'POST':
        nume = request.form['nume'].strip()
        if not nume:
            flash('Completează numele serviciului.', 'warning')
            return redirect(url_for('adauga_serviciu'))
        descriere = request.form.get('descriere', '').strip()
        get_or_create_serviciu(nume, descriere)
        db.session.commit()
        flash('Serviciu salvat cu succes.', 'success')
        return redirect(url_for('servicii'))
    return render_template('service_form.html')


@app.route('/cereri')
def cereri():
    categorie_id = request.args.get('categorie_id', type=int)
    q = request.args.get('q', '').strip()

    query = Cerere.query.join(Pacient).join(Serviciu)
    if categorie_id:
        query = query.filter(Cerere.serviciu_id == categorie_id)
    if q:
        search = f'%{q}%'
        query = query.filter(
            db.or_(
                Pacient.nume.ilike(search),
                Pacient.email.ilike(search),
                Serviciu.nume.ilike(search),
                Cerere.mesaj.ilike(search),
            )
        )
    requests = query.order_by(Cerere.id.desc()).all()
    services = Serviciu.query.order_by(Serviciu.nume).all()
    return render_template('requests.html', requests=requests, services=services, selected_service=categorie_id, q=q)


@app.route('/cerere/adauga', methods=['GET', 'POST'])
def adauga_cerere():
    services = Serviciu.query.order_by(Serviciu.nume).all()
    if request.method == 'POST':
        pacient = get_or_create_pacient(
            request.form['nume'],
            request.form['telefon'],
            request.form['email'],
        )
        serviciu = get_or_create_serviciu(request.form['serviciu'])
        data_preferata = parse_datetime(request.form.get('data_preferata'))
        cerere = Cerere(
            pacient_id=pacient.id,
            serviciu_id=serviciu.id,
            data_preferata=data_preferata,
            mesaj=request.form.get('mesaj', '').strip(),
            status='în așteptare',
        )
        db.session.add(cerere)
        db.session.commit()
        flash('Cererea a fost înregistrată.', 'success')
        return redirect(url_for('cereri'))
    return render_template('request_form.html', services=services)


@app.route('/cerere/match/<int:cerere_id>', methods=['POST'])
def match_request(cerere_id):
    cerere = Cerere.query.get_or_404(cerere_id)
    if cerere.status != 'în așteptare':
        flash('Cererea nu poate fi potrivită deoarece nu este în stare de așteptare.', 'warning')
        return redirect(url_for('cereri'))

    slot = Disponibilitate.query.filter_by(serviciu_id=cerere.serviciu_id, disponibila=True).order_by(Disponibilitate.data_ora).first()
    if not slot:
        flash('Nu există sloturi disponibile pentru acest serviciu.', 'warning')
        return redirect(url_for('cereri'))

    programare = Programare(
        pacient_id=cerere.pacient_id,
        serviciu_id=cerere.serviciu_id,
        data_ora=slot.data_ora,
        status='confirmată',
        cerere_id=cerere.id,
    )
    slot.disponibila = False
    cerere.status = 'programată'
    db.session.add(programare)
    db.session.commit()
    flash('Cererea a fost potrivită cu un slot disponibil.', 'success')
    return redirect(url_for('cereri'))


@app.route('/disponibilitate')
def disponibilitate():
    categorie_id = request.args.get('categorie_id', type=int)
    query = Disponibilitate.query.join(Serviciu)
    if categorie_id:
        query = query.filter(Disponibilitate.serviciu_id == categorie_id)
    slots = query.order_by(Disponibilitate.data_ora).all()
    services = Serviciu.query.order_by(Serviciu.nume).all()
    return render_template('availability.html', slots=slots, services=services, selected_service=categorie_id)


@app.route('/disponibilitate/adauga', methods=['GET', 'POST'])
def adauga_disponibilitate():
    if request.method == 'POST':
        serviciu = get_or_create_serviciu(request.form['serviciu'])
        data_ora = parse_datetime(request.form.get('data_ora'))
        if not data_ora:
            flash('Alege o dată și oră valide.', 'warning')
            return redirect(url_for('adauga_disponibilitate'))

        slot = Disponibilitate(
            serviciu_id=serviciu.id,
            data_ora=data_ora,
            durata_minute=int(request.form.get('durata_minute', 30)),
            disponibila=True,
        )
        db.session.add(slot)
        db.session.commit()
        flash('Slotul de disponibilitate a fost salvat.', 'success')
        return redirect(url_for('disponibilitate'))
    services = Serviciu.query.order_by(Serviciu.nume).all()
    return render_template('availability_form.html', services=services)


@app.route('/programari')
def programari():
    categorie_id = request.args.get('categorie_id', type=int)
    q = request.args.get('q', '').strip()
    query = Programare.query.join(Pacient).join(Serviciu)
    if categorie_id:
        query = query.filter(Programare.serviciu_id == categorie_id)
    if q:
        search = f'%{q}%'
        query = query.filter(
            db.or_(
                Pacient.nume.ilike(search),
                Serviciu.nume.ilike(search),
            )
        )
    appointments = query.order_by(Programare.data_ora).all()
    services = Serviciu.query.order_by(Serviciu.nume).all()
    return render_template('appointments.html', appointments=appointments, services=services, selected_service=categorie_id, q=q)


@app.route('/programare/adauga', methods=['GET', 'POST'])
def adauga_programare():
    services = Serviciu.query.order_by(Serviciu.nume).all()
    if request.method == 'POST':
        pacient = get_or_create_pacient(
            request.form['nume'],
            request.form['telefon'],
            request.form['email'],
        )
        serviciu = get_or_create_serviciu(request.form['serviciu'])
        data_ora = parse_datetime(request.form.get('data_ora'))
        if not data_ora:
            flash('Alege o dată și oră valide.', 'warning')
            return redirect(url_for('adauga_programare'))
        programare = Programare(
            pacient_id=pacient.id,
            serviciu_id=serviciu.id,
            data_ora=data_ora,
            status=request.form.get('status', 'confirmată'),
        )
        db.session.add(programare)
        db.session.commit()
        flash('Programarea a fost creată.', 'success')
        return redirect(url_for('programari'))
    return render_template('appointment_form.html', services=services, appointment=None)


@app.route('/programare/editeaza/<int:id>', methods=['GET', 'POST'])
def editeaza_programare(id):
    appointment = Programare.query.get_or_404(id)
    services = Serviciu.query.order_by(Serviciu.nume).all()
    if request.method == 'POST':
        pacient = get_or_create_pacient(
            request.form['nume'],
            request.form['telefon'],
            request.form['email'],
        )
        serviciu = get_or_create_serviciu(request.form['serviciu'])
        data_ora = parse_datetime(request.form.get('data_ora'))
        if not data_ora:
            flash('Alege o dată și oră valide.', 'warning')
            return redirect(url_for('editeaza_programare', id=id))
        appointment.pacient_id = pacient.id
        appointment.serviciu_id = serviciu.id
        appointment.data_ora = data_ora
        appointment.status = request.form.get('status', appointment.status)
        db.session.commit()
        flash('Programarea a fost actualizată.', 'success')
        return redirect(url_for('programari'))
    return render_template('appointment_form.html', services=services, appointment=appointment)


@app.route('/programare/anuleaza/<int:id>', methods=['POST'])
def anuleaza_programare(id):
    appointment = Programare.query.get_or_404(id)
    if appointment.cerere_id:
        cerere = Cerere.query.get(appointment.cerere_id)
        if cerere:
            cerere.status = 'anulată'
    db.session.delete(appointment)
    db.session.commit()
    flash('Programarea a fost anulată.', 'success')
    return redirect(url_for('programari'))


@app.route('/programari/genereaza', methods=['POST'])
def genereaza_programari():
    pending_requests = Cerere.query.filter_by(status='în așteptare').all()
    matched = 0
    for cerere in pending_requests:
        slot = Disponibilitate.query.filter_by(serviciu_id=cerere.serviciu_id, disponibila=True).order_by(Disponibilitate.data_ora).first()
        if slot:
            appointment = Programare(
                pacient_id=cerere.pacient_id,
                serviciu_id=cerere.serviciu_id,
                data_ora=slot.data_ora,
                status='confirmată',
                cerere_id=cerere.id,
            )
            slot.disponibila = False
            cerere.status = 'programată'
            db.session.add(appointment)
            matched += 1
    db.session.commit()
    flash(f'{matched} programări generate automat.', 'success' if matched else 'warning')
    return redirect(url_for('cereri'))


@app.route('/stoc')
def stoc():
    items = Stoc.query.order_by(Stoc.categorie, Stoc.nume).all()
    return render_template('stock.html', items=items)


@app.route('/stoc/adauga', methods=['GET', 'POST'])
def adauga_stoc():
    if request.method == 'POST':
        item = Stoc(
            nume=request.form['nume'].strip(),
            categorie=request.form['categorie'].strip(),
            cantitate=int(request.form.get('cantitate', 0)),
            unitate=request.form.get('unitate', 'buc').strip(),
        )
        db.session.add(item)
        db.session.commit()
        flash('Produsul a fost adăugat în stoc.', 'success')
        return redirect(url_for('stoc'))
    return render_template('stock_form.html', item=None)


@app.route('/stoc/editeaza/<int:id>', methods=['GET', 'POST'])
def editeaza_stoc(id):
    item = Stoc.query.get_or_404(id)
    if request.method == 'POST':
        item.nume = request.form['nume'].strip()
        item.categorie = request.form['categorie'].strip()
        item.cantitate = int(request.form.get('cantitate', item.cantitate))
        item.unitate = request.form.get('unitate', item.unitate).strip()
        db.session.commit()
        flash('Produsul din stoc a fost actualizat.', 'success')
        return redirect(url_for('stoc'))
    return render_template('stock_form.html', item=item)


@app.route('/stoc/sterge/<int:id>', methods=['POST'])
def sterge_stoc(id):
    item = Stoc.query.get_or_404(id)
    db.session.delete(item)
    db.session.commit()
    flash('Produsul din stoc a fost șters.', 'success')
    return redirect(url_for('stoc'))


def populate_initial_data():
    """Populează baza de date cu date inițiale dacă este goală."""
    # Verifică dacă datele au fost deja adăugate
    if Serviciu.query.first():
        return  # Datele au fost deja populate
    
    # Adăugare servicii
    servicii = [
        Serviciu(nume='Consultație', descriere='Examinare generală și consultație dentară'),
        Serviciu(nume='Curățare dini', descriere='Detartraj și curățare profesională'),
        Serviciu(nume='Tratament carie', descriere='Umplere și tratament de carie'),
        Serviciu(nume='Devitalizare', descriere='Endodonție - tratament canalului radicular'),
        Serviciu(nume='Extracție dinte', descriere='Extracție dentară'),
    ]
    for serviciu in servicii:
        db.session.add(serviciu)
    db.session.commit()
    
    # Adăugare pacienți
    pacienti = [
        Pacient(nume='Ion Popescu', telefon='0723456789', email='ion.popescu@email.com'),
        Pacient(nume='Maria Ionescu', telefon='0734567890', email='maria.ionescu@email.com'),
        Pacient(nume='Andrei Vasile', telefon='0745678901', email='andrei.vasile@email.com'),
        Pacient(nume='Elena Ciobanu', telefon='0756789012', email='elena.ciobanu@email.com'),
        Pacient(nume='George Dumitru', telefon='0767890123', email='george.dumitru@email.com'),
    ]
    for pacient in pacienti:
        db.session.add(pacient)
    db.session.commit()
    
    # Adăugare stoc
    stoc_items = [
        Stoc(nume='Freze dentare', categorie='Instrumente', cantitate=25, unitate='buc'),
        Stoc(nume='Material de umplere', categorie='Materiale', cantitate=100, unitate='seringi'),
        Stoc(nume='Anestezic local', categorie='Medicamente', cantitate=50, unitate='fiole'),
        Stoc(nume='Masca chirurgicală', categorie='Protecție', cantitate=200, unitate='buc'),
        Stoc(nume='Ghante medicale', categorie='Protecție', cantitate=500, unitate='perechi'),
        Stoc(nume='Piersă detartraj', categorie='Instrumente', cantitate=10, unitate='buc'),
    ]
    for item in stoc_items:
        db.session.add(item)
    db.session.commit()
    
    # Adăugare disponibilități (sloturi de timp)
    servicii_dict = {s.nume: s for s in Serviciu.query.all()}
    from datetime import timedelta
    
    base_date = datetime.now().replace(hour=9, minute=0, second=0, microsecond=0) + timedelta(days=1)
    
    for i in range(15):
        # 3 sloturi pe zi pentru fiecare serviciu
        for serviciu_name in ['Consultație', 'Curățare dini', 'Tratament carie']:
            for ora_offset in range(3):
                slot = Disponibilitate(
                    serviciu_id=servicii_dict[serviciu_name].id,
                    data_ora=base_date + timedelta(hours=ora_offset * 2),
                    durata_minute=30,
                    disponibila=True
                )
                db.session.add(slot)
        base_date += timedelta(days=1)
    db.session.commit()
    
    # Adăugare cereri
    pacienti_dict = {p.email: p for p in Pacient.query.all()}
    
    cereri = [
        Cerere(
            pacient_id=pacienti_dict['ion.popescu@email.com'].id,
            serviciu_id=servicii_dict['Consultație'].id,
            mesaj='Durere la dinte din spate',
            status='în așteptare'
        ),
        Cerere(
            pacient_id=pacienti_dict['maria.ionescu@email.com'].id,
            serviciu_id=servicii_dict['Curățare dini'].id,
            mesaj='Curățare de rutină',
            status='în așteptare'
        ),
        Cerere(
            pacient_id=pacienti_dict['andrei.vasile@email.com'].id,
            serviciu_id=servicii_dict['Tratament carie'].id,
            mesaj='Carie pe molarul din dreapta',
            status='în așteptare'
        ),
    ]
    for cerere in cereri:
        db.session.add(cerere)
    db.session.commit()
    
    # Adăugare programări
    programari = [
        Programare(
            pacient_id=pacienti_dict['elena.ciobanu@email.com'].id,
            serviciu_id=servicii_dict['Consultație'].id,
            data_ora=datetime.now() + timedelta(days=2, hours=10),
            status='confirmată'
        ),
        Programare(
            pacient_id=pacienti_dict['george.dumitru@email.com'].id,
            serviciu_id=servicii_dict['Curățare dini'].id,
            data_ora=datetime.now() + timedelta(days=3, hours=14),
            status='confirmată'
        ),
    ]
    for programare in programari:
        db.session.add(programare)
    db.session.commit()


if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        populate_initial_data()
    app.run(debug=True)

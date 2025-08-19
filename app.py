from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import func

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:////workspace/mdm.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'dev-secret-change-me'

db = SQLAlchemy(app)


class Material(db.Model):
    __tablename__ = 'materials'

    id = db.Column(db.Integer, primary_key=True)
    material_code = db.Column(db.String(64), unique=True, nullable=False)
    material_name = db.Column(db.String(255), nullable=False)
    material_type = db.Column(db.String(64), nullable=False)
    unit_of_measure = db.Column(db.String(32), nullable=False)
    description = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(16), nullable=False, default='Active')
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    __table_args__ = (
        db.Index('ix_material_name_uom', func.lower(material_name), unit_of_measure, unique=False),
    )


class Service(db.Model):
    __tablename__ = 'services'

    id = db.Column(db.Integer, primary_key=True)
    service_code = db.Column(db.String(64), unique=True, nullable=False)
    service_name = db.Column(db.String(255), nullable=False)
    category = db.Column(db.String(64), nullable=False)
    unit_of_measure = db.Column(db.String(32), nullable=False)
    rate = db.Column(db.Float, nullable=True)
    description = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(16), nullable=False, default='Active')
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    __table_args__ = (
        db.Index('ix_service_name_category', func.lower(service_name), category, unique=False),
    )


@app.before_first_request
def initialize_database() -> None:
    db.create_all()


@app.route('/')
def index():
    material_types = ['Raw', 'Semi-Finished', 'Finished', 'Packaging', 'Consumable']
    material_uoms = ['EA', 'KG', 'L', 'M', 'BOX']
    service_categories = ['Maintenance', 'Consulting', 'Logistics', 'IT', 'Other']
    service_uoms = ['HR', 'EA', 'JOB']
    statuses = ['Active', 'Inactive']

    return render_template(
        'index.html',
        material_types=material_types,
        material_uoms=material_uoms,
        service_categories=service_categories,
        service_uoms=service_uoms,
        statuses=statuses,
    )


@app.route('/materials', methods=['POST'])
def create_material():
    material_code = request.form.get('material_code', '').strip()
    material_name = request.form.get('material_name', '').strip()
    material_type = request.form.get('material_type', '').strip()
    unit_of_measure = request.form.get('unit_of_measure', '').strip()
    description = request.form.get('description', '').strip() or None
    status = request.form.get('status', 'Active').strip() or 'Active'

    if not material_code or not material_name or not material_type or not unit_of_measure:
        flash('All required fields must be filled for Material.', 'danger')
        return redirect(url_for('index'))

    existing_by_code = Material.query.filter_by(material_code=material_code).first()
    if existing_by_code:
        flash(f"Material with code '{material_code}' already exists.", 'warning')
        return redirect(url_for('index'))

    duplicate_like = (
        Material.query
        .filter(func.lower(Material.material_name) == func.lower(material_name))
        .filter(Material.unit_of_measure == unit_of_measure)
        .first()
    )
    if duplicate_like:
        flash('Possible duplicate Material found (same name and UoM). Please review.', 'warning')
        return redirect(url_for('index'))

    new_material = Material(
        material_code=material_code,
        material_name=material_name,
        material_type=material_type,
        unit_of_measure=unit_of_measure,
        description=description,
        status=status,
    )
    db.session.add(new_material)
    db.session.commit()

    flash('Material created successfully.', 'success')
    return redirect(url_for('list_records'))


@app.route('/services', methods=['POST'])
def create_service():
    service_code = request.form.get('service_code', '').strip()
    service_name = request.form.get('service_name', '').strip()
    category = request.form.get('category', '').strip()
    unit_of_measure = request.form.get('service_unit_of_measure', '').strip()
    rate_raw = request.form.get('rate', '').strip()
    description = request.form.get('service_description', '').strip() or None
    status = request.form.get('service_status', 'Active').strip() or 'Active'

    if not service_code or not service_name or not category or not unit_of_measure:
        flash('All required fields must be filled for Service.', 'danger')
        return redirect(url_for('index'))

    try:
        rate = float(rate_raw) if rate_raw else None
    except ValueError:
        flash('Rate must be a number.', 'danger')
        return redirect(url_for('index'))

    existing_by_code = Service.query.filter_by(service_code=service_code).first()
    if existing_by_code:
        flash(f"Service with code '{service_code}' already exists.", 'warning')
        return redirect(url_for('index'))

    duplicate_like = (
        Service.query
        .filter(func.lower(Service.service_name) == func.lower(service_name))
        .filter(Service.category == category)
        .first()
    )
    if duplicate_like:
        flash('Possible duplicate Service found (same name and category). Please review.', 'warning')
        return redirect(url_for('index'))

    new_service = Service(
        service_code=service_code,
        service_name=service_name,
        category=category,
        unit_of_measure=unit_of_measure,
        rate=rate,
        description=description,
        status=status,
    )
    db.session.add(new_service)
    db.session.commit()

    flash('Service created successfully.', 'success')
    return redirect(url_for('list_records'))


@app.route('/records')
def list_records():
    materials = Material.query.order_by(Material.created_at.desc()).all()
    services = Service.query.order_by(Service.created_at.desc()).all()
    return render_template('list.html', materials=materials, services=services)


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
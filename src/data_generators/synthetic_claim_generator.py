"""
Synthetic claim and document generators for MVP demonstration.
"""
import random
from datetime import datetime, timedelta
from typing import List, Dict, Any
from faker import Faker
import json

from src.models import Document, DocumentType, DocumentStatus
from src.utils.pdf_generator import PDFGenerator


# Use Australian locale for realistic Australian addresses, phone numbers, etc.
fake = Faker('en_AU')
Faker.seed(42)
random.seed(42)


class SyntheticClaimGenerator:
    """Generates synthetic motor claims with realistic Australian documents."""
    
    # Australian states and territories
    AU_STATES = ['NSW', 'VIC', 'QLD', 'SA', 'WA', 'TAS', 'NT', 'ACT']
    
    # Australian insurance companies
    AU_INSURANCE_COMPANIES = [
        'AAMI', 'NRMA Insurance', 'RACV', 'RACQ', 'RAA', 'Allianz', 
        'Suncorp', 'Youi', 'Budget Direct', 'QBE', 'CGU', 'GIO'
    ]
    
    # Australian police forces
    AU_POLICE_FORCES = {
        'NSW': 'NSW Police Force',
        'VIC': 'Victoria Police',
        'QLD': 'Queensland Police Service',
        'SA': 'South Australia Police',
        'WA': 'Western Australia Police',
        'TAS': 'Tasmania Police',
        'NT': 'Northern Territory Police',
        'ACT': 'Australian Federal Police'
    }
    
    # Australian incident types - varied and realistic
    AU_INCIDENT_TYPES = [
        # Multi-vehicle collisions
        {'type': 'Rear-end Collision', 'description': 'Vehicle struck from behind while stationary at traffic lights'},
        {'type': 'Roundabout Collision', 'description': 'Collision occurred at roundabout intersection'},
        {'type': 'T-bone Collision', 'description': 'Side impact collision at intersection'},
        {'type': 'Head-on Collision', 'description': 'Head-on collision on two-way road'},
        {'type': 'Side-swipe Collision', 'description': 'Vehicles collided while changing lanes'},
        {'type': 'Parking Collision', 'description': 'Collision occurred while one vehicle was parked'},
        {'type': 'Intersection Collision', 'description': 'Collision at traffic light controlled intersection'},
        # Single vehicle incidents
        {'type': 'Single Vehicle - Animal Strike', 'description': 'Vehicle collided with kangaroo on highway'},
        {'type': 'Single Vehicle - Animal Strike', 'description': 'Vehicle struck wallaby crossing road'},
        {'type': 'Single Vehicle - Animal Strike', 'description': 'Collision with wildlife (kangaroo) on country road'},
        {'type': 'Single Vehicle - Run-off Road', 'description': 'Vehicle left roadway and struck guardrail'},
        {'type': 'Single Vehicle - Run-off Road', 'description': 'Vehicle left roadway and collided with tree'},
        {'type': 'Single Vehicle - Rollover', 'description': 'Vehicle rolled over on highway'},
        {'type': 'Single Vehicle - Object Strike', 'description': 'Vehicle struck debris on roadway'},
        {'type': 'Single Vehicle - Object Strike', 'description': 'Collision with fallen tree branch'},
        # Other scenarios
        {'type': 'Hit and Run', 'description': 'Vehicle was struck while parked, other driver left scene'},
        {'type': 'Hit and Run', 'description': 'Collision occurred, other party failed to stop'},
        {'type': 'Parked Vehicle Damage', 'description': 'Vehicle damaged while parked in shopping centre'},
        {'type': 'Parked Vehicle Damage', 'description': 'Vehicle struck while parked on street'},
    ]
    
    # Incident narratives - varied and realistic
    INCIDENT_NARRATIVES = {
        'Rear-end Collision': [
            'I was stopped at a red light when I felt a sudden impact from behind. The vehicle behind me had failed to stop in time.',
            'I was stationary in traffic when another vehicle collided with the rear of my vehicle.',
            'While waiting at traffic lights, my vehicle was struck from behind by another vehicle.'
        ],
        'Roundabout Collision': [
            'I was entering the roundabout when another vehicle already in the roundabout failed to give way and collided with my vehicle.',
            'Collision occurred at roundabout when the other driver entered without giving way to traffic already circulating.',
            'I was proceeding through the roundabout when another vehicle entered without yielding, causing a collision.'
        ],
        'Single Vehicle - Animal Strike': [
            'A kangaroo suddenly appeared on the road and I was unable to avoid collision. The impact caused significant damage to the front of my vehicle.',
            'While driving on the highway at dusk, a large kangaroo jumped onto the road. I braked but could not avoid impact.',
            'Collision with kangaroo occurred on country road. The animal came from the roadside vegetation without warning.',
            'A wallaby ran across the road and I struck it, causing damage to the front bumper and bonnet.'
        ],
        'T-bone Collision': [
            'I was proceeding through the intersection with right of way when another vehicle ran a red light and struck the side of my vehicle.',
            'Collision occurred at intersection when the other driver failed to give way and struck my vehicle on the passenger side.',
            'I was turning right when another vehicle failed to stop at stop sign and collided with my vehicle.'
        ],
        'Hit and Run': [
            'My vehicle was parked when it was struck by another vehicle. The other driver left the scene without providing details.',
            'I was driving when another vehicle collided with mine and then drove away without stopping.',
            'While my vehicle was parked, another vehicle reversed into it and then left without leaving contact information.'
        ],
        'Parked Vehicle Damage': [
            'My vehicle was parked in the shopping centre car park when another vehicle collided with it while I was inside shopping.',
            'Vehicle was parked on the street when it was struck by another vehicle. I discovered the damage upon returning.',
            'While parked, another vehicle collided with mine. The other driver left a note with contact details.'
        ],
        'Single Vehicle - Run-off Road': [
            'I swerved to avoid an oncoming vehicle that had crossed the centre line, causing my vehicle to leave the roadway and strike a guardrail.',
            'Due to wet road conditions, my vehicle lost traction and left the roadway, colliding with a tree.',
            'I was forced off the road by another vehicle, causing my vehicle to leave the roadway and sustain damage.'
        ]
    }
    
    def __init__(self, generate_pdfs: bool = True):
        """
        Initialize claim generator.
        
        Args:
            generate_pdfs: Whether to generate actual PDF files
        """
        self.claim_id_counter = 1000
        self.generate_pdfs = generate_pdfs
        if generate_pdfs:
            self.pdf_generator = PDFGenerator()
        else:
            self.pdf_generator = None
    
    def _generate_australian_phone(self) -> str:
        """Generate Australian phone number."""
        # Australian mobile: 04XX XXX XXX
        # Australian landline: (0X) XXXX XXXX
        if random.random() > 0.3:
            return f"04{random.randint(10, 99)} {random.randint(100, 999)} {random.randint(100, 999)}"
        else:
            area = random.choice(['02', '03', '07', '08'])
            return f"({area}) {random.randint(1000, 9999)} {random.randint(1000, 9999)}"
    
    def _generate_australian_abn(self) -> str:
        """Generate Australian Business Number."""
        # ABN format: XX XXX XXX XXX
        return f"{random.randint(10, 99)} {random.randint(100, 999)} {random.randint(100, 999)} {random.randint(100, 999)}"
    
    def _generate_australian_registration(self, state: str = None) -> str:
        """Generate Australian vehicle registration."""
        if state is None:
            state = random.choice(self.AU_STATES)
        
        # Format varies by state, but common formats:
        # NSW: ABC-123 or ABC-12-AB
        # VIC: ABC-123 or 1AB-2CD
        # QLD: ABC-123 or 123-ABC
        formats = [
            f"{fake.bothify(text='???')}-{random.randint(100, 999)}",
            f"{fake.bothify(text='??')}-{random.randint(10, 99)}-{fake.bothify(text='??')}",
            f"{random.randint(1, 9)}{fake.bothify(text='??')}-{random.randint(1, 9)}{fake.bothify(text='??')}",
        ]
        rego = random.choice(formats)
        return f"{rego} ({state})"
    
    def _generate_australian_address(self) -> str:
        """Generate Australian address."""
        # Faker en_AU generates Australian addresses with proper format
        # Format: Street Number Street Name, Suburb State Postcode
        street_address = fake.street_address()  # e.g., "123 Main Street"
        suburb = fake.city()  # In AU locale, this generates Australian suburbs
        state = random.choice(self.AU_STATES)
        postcode = fake.postcode()  # Australian 4-digit postcode
        
        # Ensure proper Australian address format
        return f"{street_address}, {suburb} {state} {postcode}"
    
    def _generate_police_station(self, state: str = None) -> str:
        """Generate Australian police station name."""
        if state is None:
            state = random.choice(self.AU_STATES)
        force = self.AU_POLICE_FORCES[state]
        suburb = fake.city()
        return f"{suburb} Police Station - {force}"
        
    def generate_claim_id(self) -> str:
        """Generate a unique claim ID."""
        claim_id = f"CLM-{self.claim_id_counter:06d}"
        self.claim_id_counter += 1
        return claim_id
    
    def generate_incident_date(self, days_ago: int = None) -> datetime:
        """Generate incident date."""
        if days_ago is None:
            days_ago = random.randint(1, 60)
        return datetime.now() - timedelta(days=days_ago)
    
    def generate_fnol(self, claim_id: str, incident_date: datetime, incident_type: str = None, 
                      incident_description: str = None, documentation_quality: str = 'good',
                      incident_location: str = None, policyholder_address: str = None) -> Document:
        """Generate Australian First Notice of Loss form."""
        # Documentation quality affects delay and completeness
        quality_delays = {'excellent': (0, 2), 'good': (1, 5), 'fair': (3, 8), 'poor': (5, 15)}
        delay_range = quality_delays.get(documentation_quality, (1, 5))
        fnol_delay_days = random.randint(delay_range[0], delay_range[1])
        fnol_date = incident_date + timedelta(days=fnol_delay_days)
        state = random.choice(self.AU_STATES)
        insurance_company = random.choice(self.AU_INSURANCE_COMPANIES)
        
        # Select incident type if not provided
        if incident_type is None:
            incident_info = random.choice(self.AU_INCIDENT_TYPES)
            incident_type = incident_info['type']
            incident_description = incident_info['description']
        
        # Use provided incident location or generate one
        if incident_location is None:
            incident_location = self._generate_australian_address()
        if policyholder_address is None:
            policyholder_address = self._generate_australian_address()
        
        # Generate realistic description based on incident type
        if incident_description is None:
            narratives = self.INCIDENT_NARRATIVES.get(incident_type, [])
            if narratives:
                incident_description = random.choice(narratives)
            else:
                incident_description = f"Motor vehicle incident occurred at {incident_location}"
        
        # Documentation quality affects detail level
        if documentation_quality == 'excellent':
            description_detail = incident_description + f" The incident occurred at approximately {incident_date.strftime('%I:%M %p')} on {incident_date.strftime('%A, %d %B %Y')}. Weather conditions were {random.choice(['clear', 'overcast', 'light rain'])}. Road conditions were {random.choice(['dry', 'wet', 'damp'])}."
        elif documentation_quality == 'good':
            description_detail = incident_description + f" Incident occurred at {incident_date.strftime('%I:%M %p')}."
        elif documentation_quality == 'fair':
            description_detail = incident_description[:150] + "..."
        else:  # poor
            description_detail = incident_type + " incident occurred."
        
        content = f"""
FIRST NOTICE OF LOSS - MOTOR VEHICLE CLAIM
{insurance_company}

Claim Number: {claim_id}
Date of Loss: {incident_date.strftime('%d/%m/%Y %I:%M %p')}
Date Reported: {fnol_date.strftime('%d/%m/%Y %I:%M %p')}
Delay: {fnol_delay_days} days

POLICYHOLDER INFORMATION:
Name: {fake.name()}
Policy Number: POL-{random.randint(100000, 999999)}
Date of Birth: {fake.date_of_birth(minimum_age=25, maximum_age=70).strftime('%d/%m/%Y')}
Contact: {self._generate_australian_phone()}
Email: {fake.email()}
Address: {policyholder_address}

VEHICLE INFORMATION:
Make/Model: {random.choice(['Toyota Camry', 'Holden Commodore', 'Ford Ranger', 'Mazda CX-5', 'Hyundai i30', 'Mitsubishi Triton', 'Nissan Navara', 'Toyota Hilux', 'Holden Colorado', 'Mazda BT-50'])}
Registration: {self._generate_australian_registration(state)}
Year: {random.randint(2015, 2024)}
VIN: {fake.vin()}

INCIDENT DETAILS:
Location: {incident_location}
Type: {incident_type}
Description: {description_detail}

DAMAGE DESCRIPTION:
{random.choice(['Front bumper damage', 'Rear end collision', 'Side impact', 'Front and rear damage', 'Minor scratches', 'Panel damage', 'Windscreen damage'])}

THIRD PARTY INFORMATION:
Name: {fake.name() if random.random() > 0.3 else 'Unknown'}
Registration: {self._generate_australian_registration() if random.random() > 0.3 else 'Not provided'}
Contact: {self._generate_australian_phone() if random.random() > 0.3 else 'Not provided'}

WITNESSES:
{self._generate_witnesses()}

POLICE INVOLVEMENT:
Police Report Number: {fake.bothify(text='#########') if random.random() > 0.4 else 'Not yet obtained'}
Officer Name: {fake.name() if random.random() > 0.4 else 'N/A'}
Station: {self._generate_police_station(state) if random.random() > 0.4 else 'N/A'}

SIGNATURE: [Electronic Signature]
Date: {fnol_date.strftime('%d/%m/%Y')}
        """.strip()
        
        return Document(
            document_id=f"DOC-{claim_id}-001",
            claim_id=claim_id,
            document_type=DocumentType.FNOL,
            title=f"FNOL - {claim_id}",
            content=content,
            metadata={
                "form_version": "2.1",
                "submission_method": random.choice(["Online", "Phone", "Mobile App"]),
                "completeness": random.choice(["Complete", "Partial"])
            },
            source="ClaimCenter",
            author=fake.name(),
            created_date=fnol_date,
            received_date=fnol_date,
            page_count=2,
            status=DocumentStatus.PROCESSED
        )
    
    def generate_claimant_statement(self, claim_id: str, incident_date: datetime, incident_type: str = None,
                                    incident_description: str = None, documentation_quality: str = 'good',
                                    incident_location: str = None) -> Document:
        """Generate Australian claimant statement."""
        # Use provided incident location or generate one
        if incident_location is None:
            incident_location = self._generate_australian_address()
        
        statement_date = incident_date + timedelta(days=random.randint(1, 5))
        
        # Generate statement narrative based on incident type
        if incident_type and incident_type in self.INCIDENT_NARRATIVES:
            narratives = self.INCIDENT_NARRATIVES[incident_type]
            base_narrative = random.choice(narratives)
        else:
            base_narrative = self._generate_statement_narrative()
        
        # Quality affects detail level
        if documentation_quality == 'excellent':
            narrative = base_narrative + f" I was travelling at approximately {random.randint(50, 80)} km/h. The road was {random.choice(['dry', 'wet'])} and visibility was {random.choice(['good', 'clear', 'reduced due to weather'])}. I immediately applied the brakes and attempted to avoid the collision. After the incident, I checked on any other parties involved and contacted emergency services."
        elif documentation_quality == 'good':
            narrative = base_narrative + f" I was driving within the speed limit. After the collision, I stopped and exchanged details with the other party."
        elif documentation_quality == 'fair':
            narrative = base_narrative[:200] + "..."
        else:  # poor
            narrative = f"Incident occurred. {base_narrative[:100]}"
        
        content = f"""
CLAIMANT STATEMENT

Claim Number: {claim_id}
Statement Date: {statement_date.strftime('%d/%m/%Y')}
Statement Taken By: {fake.name()} (Claims Consultant)

STATEMENT OF: {fake.name()}
Address: {incident_location}
Contact: {self._generate_australian_phone()}
Date of Birth: {fake.date_of_birth(minimum_age=25, maximum_age=70).strftime('%d/%m/%Y')}
Driver Licence Number: {fake.bothify(text='??#######')}

INCIDENT DATE: {incident_date.strftime('%d/%m/%Y at %I:%M %p')}
LOCATION: {incident_location}

STATEMENT:
On {incident_date.strftime('%A, %d %B %Y')} at approximately {incident_date.strftime('%I:%M %p')}, 
I was driving my vehicle near {incident_location} when the incident occurred.

{narrative}

I confirm that the above statement is true and accurate to the best of my knowledge and belief.

SIGNATURE: [Signature]
Date: {statement_date.strftime('%d/%m/%Y')}
Witnessed By: {fake.name() if random.random() > 0.5 else 'N/A'}
        """.strip()
        
        return Document(
            document_id=f"DOC-{claim_id}-002",
            claim_id=claim_id,
            document_type=DocumentType.CLAIMANT_STATEMENT,
            title=f"Claimant Statement - {claim_id}",
            content=content,
            metadata={
                "statement_type": "Formal",
                "witnessed": random.choice([True, False]),
                "signed": random.choice([True, False])
            },
            source="ClaimCenter",
            author=fake.name(),
            created_date=statement_date,
            received_date=statement_date,
            page_count=1,
            status=DocumentStatus.PROCESSED
        )
    
    def generate_police_report(self, claim_id: str, incident_date: datetime, incident_type: str = None,
                              incident_description: str = None, documentation_quality: str = 'good',
                              incident_location: str = None) -> Document:
        """Generate Australian police report."""
        # Use provided incident location or generate one
        if incident_location is None:
            incident_location = self._generate_australian_address()
        
        # Quality affects report timing and detail
        quality_delays = {'excellent': (0, 1), 'good': (0, 2), 'fair': (1, 4), 'poor': (2, 7)}
        delay_range = quality_delays.get(documentation_quality, (0, 2))
        report_date = incident_date + timedelta(days=random.randint(delay_range[0], delay_range[1]))
        state = random.choice(self.AU_STATES)
        police_force = self.AU_POLICE_FORCES[state]
        event_number = fake.bothify(text='#########')
        officer_rank = random.choice(['Constable', 'Senior Constable', 'Sergeant', 'Senior Sergeant'])
        
        # Determine if single or multi-vehicle
        is_single_vehicle = 'Single Vehicle' in incident_type if incident_type else random.random() > 0.6
        
        # Generate police narrative based on incident type
        if incident_type == 'Single Vehicle - Animal Strike':
            police_narrative = f"Officers attended a single vehicle collision involving wildlife. Driver reported striking a kangaroo/wallaby on the roadway. Vehicle sustained front-end damage. No other vehicles involved. Driver was not injured. Wildlife was deceased at scene. Road conditions were {random.choice(['dry', 'wet'])}. No charges laid."
        elif incident_type == 'Roundabout Collision':
            police_narrative = f"Collision occurred at roundabout intersection. Driver of Vehicle 2 failed to give way to Vehicle 1 which was already in the roundabout. Both vehicles sustained damage. No serious injuries reported. Traffic was {random.choice(['light', 'moderate'])} at time of incident."
        elif incident_type == 'Hit and Run':
            police_narrative = f"Hit and run incident reported. Victim's vehicle was {random.choice(['parked', 'stationary', 'moving'])} when struck by unknown vehicle. Other vehicle left scene without providing details. Investigation ongoing. Witnesses {random.choice(['present', 'sought'])}."
        elif is_single_vehicle:
            police_narrative = f"Single vehicle incident. Driver reported {random.choice(['leaving roadway', 'losing control', 'striking object'])}. Vehicle sustained damage. Driver was {random.choice(['not injured', 'minor injuries - no medical attention required'])}. Road conditions: {random.choice(['dry', 'wet', 'damp'])}."
        else:
            police_narrative = self._generate_police_narrative()
        
        # Quality affects narrative detail
        if documentation_quality == 'poor':
            police_narrative = "Motor vehicle collision reported. Details to follow."
        
        vehicles_section = ""
        if is_single_vehicle:
            vehicles_section = f"""
VEHICLES INVOLVED:
Vehicle 1:
- Registration: {self._generate_australian_registration(state)}
- Make/Model: {random.choice(['Toyota Camry', 'Holden Commodore', 'Ford Ranger', 'Mazda CX-5', 'Toyota Hilux'])}
- Driver: {fake.name()}
- Licence Number: {fake.bothify(text='??#######')}
- Damage: {random.choice(['Front bumper', 'Front end', 'Bonnet and grille', 'Front and side', 'Multiple areas'])}
- Injuries: {random.choice(['None', 'Minor'])}
- At Fault: Under investigation
"""
        else:
            vehicles_section = f"""
VEHICLES INVOLVED:
Vehicle 1:
- Registration: {self._generate_australian_registration(state)}
- Make/Model: {random.choice(['Toyota Camry', 'Holden Commodore', 'Ford Ranger', 'Mazda CX-5'])}
- Driver: {fake.name()}
- Licence Number: {fake.bothify(text='??#######')}
- Damage: {random.choice(['Front bumper', 'Rear end', 'Side panel', 'Multiple areas', 'Front and rear'])}
- Injuries: {random.choice(['None', 'Minor', 'Moderate'])}
- At Fault: {random.choice(['Yes', 'No', 'Under investigation'])}

Vehicle 2:
- Registration: {self._generate_australian_registration(state)}
- Make/Model: {random.choice(['Toyota Camry', 'Holden Commodore', 'Ford Ranger', 'Mazda CX-5'])}
- Driver: {fake.name()}
- Licence Number: {fake.bothify(text='??#######')}
- Damage: {random.choice(['Front bumper', 'Rear end', 'Side panel', 'Multiple areas', 'Front and rear'])}
- Injuries: {random.choice(['None', 'Minor', 'Moderate'])}
- At Fault: {random.choice(['Yes', 'No', 'Under investigation'])}
"""
        
        content = f"""
POLICE INCIDENT REPORT
{police_force}

Event Number: {event_number}
Report Date: {report_date.strftime('%d/%m/%Y')}
Time: {report_date.strftime('%I:%M %p')}
Officer: {officer_rank} {fake.name()}
Badge Number: {random.randint(10000, 99999)}
Station: {self._generate_police_station(state)}

INCIDENT DETAILS:
Date/Time: {incident_date.strftime('%d/%m/%Y at %I:%M %p')}
Location: {incident_location}
Type: {incident_type if incident_type else 'Motor Vehicle Collision'}
Weather Conditions: {random.choice(['Fine', 'Overcast', 'Rain', 'Heavy Rain', 'Fog'])}
Road Surface: {random.choice(['Dry', 'Wet', 'Damp', 'Slippery'])}
Lighting Conditions: {random.choice(['Daylight', 'Dusk', 'Dark - Streetlights', 'Dark - No lighting'])}
Traffic Conditions: {random.choice(['Light', 'Moderate', 'Heavy', 'Congested'])}
{vehicles_section}
NARRATIVE:
{police_narrative}

CHARGES/VIOLATIONS:
{random.choice(['None', 'Careless driving', 'Failure to give way', 'Speeding', 'Under investigation', 'Negligent driving', 'Following too closely'])}

OFFICER SIGNATURE: [Signature]
Rank: {officer_rank}
Name: {fake.name()}
Date: {report_date.strftime('%d/%m/%Y')}
        """.strip()
        
        return Document(
            document_id=f"DOC-{claim_id}-003",
            claim_id=claim_id,
            document_type=DocumentType.POLICE_REPORT,
            title=f"Police Report - Event {event_number}",
            content=content,
            metadata={
                "event_number": event_number,
                "official": True,
                "verification_status": "Verified"
            },
            source="Police Department",
            author=fake.name(),
            created_date=report_date,
            received_date=report_date + timedelta(days=random.randint(1, 5)),
            page_count=2,
            status=DocumentStatus.PROCESSED
        )
    
    def generate_repair_quote(self, claim_id: str, incident_date: datetime) -> Document:
        """Generate Australian repair quote."""
        quote_date = incident_date + timedelta(days=random.randint(3, 14))
        repairer = random.choice(['ABC Auto Repairs', 'City Panel Works', 'Premium Collision Centre', 'Quick Fix Motors', 'Metro Smash Repairs', 'Capital Panel & Paint'])
        state = random.choice(self.AU_STATES)
        
        labour_hours = random.randint(8, 20)
        labour_rate = random.randint(95, 150)  # Australian labour rates
        labour_total = labour_hours * labour_rate
        parts_total = random.randint(1500, 5000)
        subtotal = labour_total + parts_total
        gst = round(subtotal * 0.10, 2)  # 10% GST
        total = subtotal + gst
        
        content = f"""
REPAIR QUOTE

Quote Number: QTE-{random.randint(10000, 99999)}
Date: {quote_date.strftime('%d/%m/%Y')}
Claim Number: {claim_id}

REPAIRER:
{repairer}
{self._generate_australian_address()}
ABN: {self._generate_australian_abn()}
Phone: {self._generate_australian_phone()}
Email: {fake.email()}

VEHICLE:
Make/Model: {random.choice(['Toyota Camry', 'Holden Commodore', 'Ford Ranger', 'Mazda CX-5'])}
Registration: {self._generate_australian_registration(state)}
VIN: {fake.vin()}

DAMAGE ASSESSMENT:
{self._generate_repair_items()}

LABOUR:
{labour_hours} hours @ ${labour_rate:.2f}/hour = ${labour_total:.2f}

PARTS:
{self._generate_parts_list()}

SUBTOTAL: ${subtotal:.2f}
GST (10%): ${gst:.2f}
TOTAL INCLUDING GST: ${total:.2f}

VALID UNTIL: {(quote_date + timedelta(days=30)).strftime('%d/%m/%Y')}

AUTHORISED BY: {fake.name()}
SIGNATURE: [Signature]
        """.strip()
        
        return Document(
            document_id=f"DOC-{claim_id}-004",
            claim_id=claim_id,
            document_type=DocumentType.REPAIR_QUOTE,
            title=f"Repair Quote - {repairer}",
            content=content,
            metadata={
                "repairer_name": repairer,
                "quote_amount": random.randint(2200, 8800),
                "authorised": random.choice([True, False])
            },
            source=repairer,
            author=fake.name(),
            created_date=quote_date,
            received_date=quote_date + timedelta(days=random.randint(0, 2)),
            page_count=2,
            status=DocumentStatus.PROCESSED
        )
    
    def generate_correspondence(self, claim_id: str, incident_date: datetime, doc_type: DocumentType, incident_location: str = None) -> Document:
        """Generate Australian email or SMS correspondence."""
        corr_date = incident_date + timedelta(days=random.randint(1, 20))
        insurance_company = random.choice(self.AU_INSURANCE_COMPANIES)
        
        if doc_type == DocumentType.CORRESPONDENCE_EMAIL:
            content = f"""
EMAIL CORRESPONDENCE

From: {fake.email()}
To: claims@{insurance_company.lower().replace(' ', '')}.com.au
Date: {corr_date.strftime('%d/%m/%Y %I:%M %p')}
Subject: Re: Claim {claim_id} - Additional Information

Dear Claims Team,

{self._generate_email_body()}

Kind regards,
{fake.name()}
            """.strip()
        else:
            content = f"""
SMS CORRESPONDENCE

From: {self._generate_australian_phone()}
To: Claims SMS Service
Date: {corr_date.strftime('%d/%m/%Y %I:%M %p')}
Claim: {claim_id}

{self._generate_sms_body()}
            """.strip()
        
        return Document(
            document_id=f"DOC-{claim_id}-{random.randint(100, 999)}",
            claim_id=claim_id,
            document_type=doc_type,
            title=f"{doc_type.value} - {corr_date.strftime('%d/%m/%Y')}",
            content=content,
            metadata={
                "direction": random.choice(["Inbound", "Outbound"]),
                "priority": random.choice(["Normal", "Urgent"])
            },
            source="ClaimCenter",
            author=fake.name(),
            created_date=corr_date,
            received_date=corr_date,
            page_count=1,
            status=DocumentStatus.PROCESSED
        )
    
    def generate_call_transcript(self, claim_id: str, incident_date: datetime, incident_location: str = None) -> Document:
        """Generate Australian call transcript."""
        call_date = incident_date + timedelta(days=random.randint(0, 15))
        insurance_company = random.choice(self.AU_INSURANCE_COMPANIES)
        
        content = f"""
CALL TRANSCRIPT

Call ID: CALL-{random.randint(100000, 999999)}
Date/Time: {call_date.strftime('%d/%m/%Y %I:%M %p')}
Duration: {random.randint(5, 25)} minutes
Claim: {claim_id}
Company: {insurance_company}

PARTICIPANTS:
Agent: {fake.name()} (Claims Consultant)
Caller: {fake.name()} (Policyholder)
Caller Phone: {self._generate_australian_phone()}

TRANSCRIPT:
Agent: Thank you for calling {insurance_company}. How can I assist you today?

Caller: I'm calling about my claim {claim_id}. I wanted to provide some additional information.

{self._generate_call_dialogue()}

Agent: Thank you for that information. We'll update your claim file.

[Call ends]

NOTES:
- Caller provided additional details about incident
- Requested update on claim status
- No concerns raised
        """.strip()
        
        return Document(
            document_id=f"DOC-{claim_id}-{random.randint(100, 999)}",
            claim_id=claim_id,
            document_type=DocumentType.CALL_TRANSCRIPT,
            title=f"Call Transcript - {call_date.strftime('%d/%m/%Y')}",
            content=content,
            metadata={
                "call_type": random.choice(["Inbound", "Outbound"]),
                "quality": random.choice(["Good", "Fair", "Poor"])
            },
            source="Call Center System",
            author=fake.name(),
            created_date=call_date,
            received_date=call_date,
            page_count=2,
            status=DocumentStatus.PROCESSED
        )
    
    def generate_third_party_statement(self, claim_id: str, incident_date: datetime, incident_location: str = None) -> Document:
        """Generate Australian third party statement."""
        # Use provided incident location or generate one
        if incident_location is None:
            incident_location = self._generate_australian_address()
        
        statement_date = incident_date + timedelta(days=random.randint(2, 7))
        state = random.choice(self.AU_STATES)
        
        content = f"""
THIRD PARTY STATEMENT

Claim Number: {claim_id}
Statement Date: {statement_date.strftime('%d/%m/%Y')}
Statement Taken By: {fake.name()} (Claims Consultant)

STATEMENT OF: {fake.name()}
Address: {self._generate_australian_address()}
Contact: {self._generate_australian_phone()}
Driver Licence Number: {fake.bothify(text='??#######')}
Vehicle Registration: {self._generate_australian_registration(state)}

INCIDENT DATE: {incident_date.strftime('%d/%m/%Y at %I:%M %p')}
LOCATION: {incident_location}

STATEMENT:
I was involved in the motor vehicle incident on {incident_date.strftime('%A, %d %B %Y')} at approximately {incident_date.strftime('%I:%M %p')}.

{self._generate_statement_narrative()}

I confirm that the above statement is true and accurate to the best of my knowledge and belief.

SIGNATURE: [Signature]
Date: {statement_date.strftime('%d/%m/%Y')}
Witnessed By: {fake.name() if random.random() > 0.5 else 'N/A'}
        """.strip()
        
        return Document(
            document_id=f"DOC-{claim_id}-{random.randint(100, 999)}",
            claim_id=claim_id,
            document_type=DocumentType.THIRD_PARTY_STATEMENT,
            title=f"Third Party Statement - {statement_date.strftime('%d/%m/%Y')}",
            content=content,
            metadata={
                "statement_type": "Third Party",
                "witnessed": random.choice([True, False]),
                "signed": random.choice([True, False])
            },
            source="ClaimCenter",
            author=fake.name(),
            created_date=statement_date,
            received_date=statement_date,
            page_count=1,
            status=DocumentStatus.PROCESSED
        )
    
    def generate_photo_metadata(self, claim_id: str, incident_date: datetime, incident_location: str = None) -> Document:
        """Generate photo metadata document."""
        photo_date = incident_date + timedelta(days=random.randint(0, 2))
        
        content = f"""
PHOTO METADATA

Claim: {claim_id}
Photo Date: {photo_date.strftime('%d/%m/%Y %I:%M %p')}
Number of Photos: {random.randint(3, 12)}

PHOTOS:
{self._generate_photo_list()}

METADATA SUMMARY:
- GPS Location: {fake.latitude():.6f}, {fake.longitude():.6f}
- Device: {random.choice(['iPhone 12', 'Samsung Galaxy S21', 'iPhone 13', 'Unknown'])}
- Resolution: {random.choice(['4032x3024', '4000x3000', 'Unknown'])}
- File Format: JPEG
- Total Size: {random.randint(5, 25)} MB

VERIFICATION:
Photos verified: {random.choice(['Yes', 'Pending', 'No'])}
EXIF data intact: {random.choice(['Yes', 'Partial', 'No'])}
        """.strip()
        
        return Document(
            document_id=f"DOC-{claim_id}-{random.randint(100, 999)}",
            claim_id=claim_id,
            document_type=DocumentType.PHOTO,
            title=f"Photo Metadata - {photo_date.strftime('%d/%m/%Y')}",
            content=content,
            metadata={
                "photo_count": random.randint(3, 12),
                "verified": random.choice([True, False]),
                "exif_available": random.choice([True, False])
            },
            source="Mobile Upload",
            author=fake.name(),
            created_date=photo_date,
            received_date=photo_date,
            page_count=1,
            status=DocumentStatus.PROCESSED
        )
    
    def generate_full_claim(self, claim_id: str = None, include_optional: bool = True, 
                           pre_adjudication: bool = True, documentation_quality: str = None) -> Dict[str, Any]:
        """
        Generate a complete claim with all documents.
        
        Args:
            claim_id: Optional claim ID
            include_optional: Include optional documents
            pre_adjudication: If True, only include pre-adjudication documents (no repair quotes)
            documentation_quality: 'excellent', 'good', 'fair', 'poor', or None for random
        """
        if claim_id is None:
            claim_id = self.generate_claim_id()
        
        incident_date = self.generate_incident_date()
        
        # Select incident type
        incident_info = random.choice(self.AU_INCIDENT_TYPES)
        incident_type = incident_info['type']
        incident_description = incident_info['description']
        
        # Generate consistent location and addresses ONCE for the entire claim
        incident_location = self._generate_australian_address()
        policyholder_address = self._generate_australian_address()
        
        # Determine documentation quality if not specified
        if documentation_quality is None:
            quality_roll = random.random()
            if quality_roll > 0.7:
                documentation_quality = 'excellent'
            elif quality_roll > 0.4:
                documentation_quality = 'good'
            elif quality_roll > 0.2:
                documentation_quality = 'fair'
            else:
                documentation_quality = 'poor'
        
        # Core pre-adjudication documents - pass consistent location
        documents = [
            self.generate_fnol(claim_id, incident_date, incident_type, incident_description, documentation_quality, incident_location, policyholder_address),
            self.generate_claimant_statement(claim_id, incident_date, incident_type, incident_description, documentation_quality, incident_location),
            self.generate_police_report(claim_id, incident_date, incident_type, incident_description, documentation_quality, incident_location),
        ]
        
        # Repair quotes only if post-adjudication
        if not pre_adjudication:
            documents.append(self.generate_repair_quote(claim_id, incident_date))
        
        if include_optional:
            # Documentation quality affects optional document inclusion
            optional_probabilities = {
                'excellent': {'email': 0.8, 'sms': 0.7, 'call': 0.8, 'photo': 0.9, 'third_party': 0.8},
                'good': {'email': 0.6, 'sms': 0.5, 'call': 0.6, 'photo': 0.7, 'third_party': 0.6},
                'fair': {'email': 0.4, 'sms': 0.3, 'call': 0.4, 'photo': 0.5, 'third_party': 0.4},
                'poor': {'email': 0.2, 'sms': 0.1, 'call': 0.2, 'photo': 0.2, 'third_party': 0.2}
            }
            probs = optional_probabilities.get(documentation_quality, optional_probabilities['good'])
            
            if random.random() < probs['email']:
                documents.append(self.generate_correspondence(claim_id, incident_date, DocumentType.CORRESPONDENCE_EMAIL, incident_location))
            if random.random() < probs['sms']:
                documents.append(self.generate_correspondence(claim_id, incident_date, DocumentType.CORRESPONDENCE_SMS, incident_location))
            if random.random() < probs['call']:
                documents.append(self.generate_call_transcript(claim_id, incident_date, incident_location))
            if random.random() < probs['photo']:
                documents.append(self.generate_photo_metadata(claim_id, incident_date, incident_location))
            # Third party statements are pre-adjudication
            if random.random() < probs['third_party']:
                documents.append(self.generate_third_party_statement(claim_id, incident_date, incident_location))
        
        # Generate PDFs if enabled
        if self.generate_pdfs and self.pdf_generator:
            for doc in documents:
                try:
                    pdf_path = self.pdf_generator.create_pdf(
                        document_id=doc.document_id,
                        title=doc.title,
                        content=doc.content,
                        document_type=doc.document_type.value,
                        claim_id=claim_id,
                        created_date=doc.created_date,
                        metadata=doc.metadata
                    )
                    # Update document with PDF path
                    doc.file_path = pdf_path
                except Exception as e:
                    print(f"Warning: Could not generate PDF for {doc.document_id}: {e}")
        
        return {
            "claim_id": claim_id,
            "incident_date": incident_date.isoformat(),
            "incident_type": incident_type,
            "documents": [doc.model_dump() for doc in documents]
        }
    
    def _generate_witnesses(self) -> str:
        """Generate witness information."""
        if random.random() > 0.6:
            return f"Witness 1: {fake.name()}, Contact: {self._generate_australian_phone()}"
        return "No witnesses identified"
    
    def _generate_statement_narrative(self) -> str:
        """Generate statement narrative."""
        narratives = [
            f"I was proceeding through the intersection when the other vehicle failed to give way, resulting in a collision.",
            f"I was stopped at a red light when I was rear-ended by the vehicle behind me.",
            f"I was making a right turn when the oncoming vehicle struck my vehicle on the passenger side.",
            f"I was parked when another vehicle collided with mine while attempting to park.",
            f"I was changing lanes when the collision occurred. The other driver may not have seen my indicator.",
        ]
        return random.choice(narratives)
    
    def _generate_police_narrative(self) -> str:
        """Generate police report narrative."""
        return f"Officers responded to a motor vehicle collision at the above location. Both vehicles sustained damage. Drivers were interviewed at the scene. No serious injuries reported. Investigation ongoing."
    
    def _generate_repair_items(self) -> str:
        """Generate repair items."""
        items = [
            "Remove and replace front bumper",
            "Repair front left quarter panel",
            "Replace headlight assembly",
            "Repair and respray bonnet",
            "Remove and replace rear bumper",
            "Repair rear quarter panel",
        ]
        selected = random.sample(items, k=random.randint(2, 4))
        return "\n".join([f"- {item}" for item in selected])
    
    def _generate_parts_list(self) -> str:
        """Generate parts list."""
        parts = [
            ("Bumper cover", random.randint(300, 800)),
            ("Headlight assembly", random.randint(400, 1200)),
            ("Quarter panel", random.randint(500, 1000)),
            ("Bonnet", random.randint(600, 1500)),
        ]
        selected = random.sample(parts, k=random.randint(2, 3))
        return "\n".join([f"- {part[0]}: ${part[1]:.2f}" for part in selected])
    
    def _generate_email_body(self) -> str:
        """Generate email body."""
        return f"I wanted to follow up on my claim and provide some additional context. {fake.text(max_nb_chars=150)}"
    
    def _generate_sms_body(self) -> str:
        """Generate SMS body."""
        return f"Hi, just checking status of claim {fake.bothify(text='CLM-######')}. Thanks!"
    
    def _generate_call_dialogue(self) -> str:
        """Generate call dialogue."""
        return f"""
Caller: I wanted to clarify that the incident happened at around {random.randint(2, 6)}pm, not {random.randint(7, 9)}pm as I initially stated.

Agent: Thank you for that clarification. I'll update the file.

Caller: Also, I've now received the police report number. It's {fake.bothify(text='#########')}.

Agent: Perfect, I'll add that to your claim.
        """.strip()
    
    def _generate_photo_list(self) -> str:
        """Generate photo list."""
        photos = [
            "Front view - showing bumper damage",
            "Rear view - showing tail light damage",
            "Side view - showing panel damage",
            "Close-up - bumper detail",
            "Close-up - headlight damage",
            "Damage area - quarter panel",
        ]
        selected = random.sample(photos, k=random.randint(3, 6))
        return "\n".join([f"{i+1}. {photo}" for i, photo in enumerate(selected)])

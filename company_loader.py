"""Company data loading and management."""

import pandas as pd
import asyncio
from typing import List, Dict, Any
from loguru import logger
import os
from datetime import datetime

from database import db_manager


class CompanyLoader:
    """Handles loading and managing company data."""
    
    def __init__(self, csv_file: str = "data/australian_companies.csv"):
        self.csv_file = csv_file
    
    def create_sample_companies_csv(self):
        """Create a sample CSV file with Australian companies if it doesn't exist."""
        if os.path.exists(self.csv_file):
            return
        
        # Create data directory if it doesn't exist
        os.makedirs(os.path.dirname(self.csv_file), exist_ok=True)
        
        # Sample Australian companies across various industries
        companies_data = [
            # Banking & Finance
            {"company_name": "Commonwealth Bank", "career_url": "https://www.commbank.com.au/careers", "industry": "Banking", "size": "Large"},
            {"company_name": "Westpac", "career_url": "https://www.westpac.com.au/about-westpac/careers/", "industry": "Banking", "size": "Large"},
            {"company_name": "NAB", "career_url": "https://careers.nab.com.au/", "industry": "Banking", "size": "Large"},
            {"company_name": "ANZ", "career_url": "https://www.anz.com.au/about-us/careers/", "industry": "Banking", "size": "Large"},
            {"company_name": "Macquarie Group", "career_url": "https://www.macquarie.com/au/en/careers.html", "industry": "Banking", "size": "Large"},
            
            # Retail
            {"company_name": "Woolworths", "career_url": "https://www.woolworthsgroup.com.au/page/careers/", "industry": "Retail", "size": "Large"},
            {"company_name": "Coles", "career_url": "https://www.colesgroup.com.au/careers", "industry": "Retail", "size": "Large"},
            {"company_name": "Wesfarmers", "career_url": "https://www.wesfarmers.com.au/careers", "industry": "Retail", "size": "Large"},
            {"company_name": "JB Hi-Fi", "career_url": "https://www.jbhifi.com.au/careers", "industry": "Retail", "size": "Medium"},
            {"company_name": "Harvey Norman", "career_url": "https://www.harveynorman.com.au/careers", "industry": "Retail", "size": "Medium"},
            
            # Technology
            {"company_name": "Telstra", "career_url": "https://www.telstra.com.au/careers", "industry": "Technology", "size": "Large"},
            {"company_name": "Optus", "career_url": "https://www.optus.com.au/about/careers", "industry": "Technology", "size": "Large"},
            {"company_name": "Atlassian", "career_url": "https://www.atlassian.com/careers", "industry": "Technology", "size": "Large"},
            {"company_name": "Canva", "career_url": "https://www.canva.com/careers/", "industry": "Technology", "size": "Large"},
            {"company_name": "Afterpay", "career_url": "https://www.afterpay.com/careers", "industry": "Technology", "size": "Medium"},
            
            # Mining & Resources
            {"company_name": "BHP", "career_url": "https://www.bhp.com/careers", "industry": "Mining", "size": "Large"},
            {"company_name": "Rio Tinto", "career_url": "https://www.riotinto.com/careers", "industry": "Mining", "size": "Large"},
            {"company_name": "Fortescue Metals Group", "career_url": "https://www.fmgl.com.au/careers", "industry": "Mining", "size": "Large"},
            {"company_name": "Woodside Energy", "career_url": "https://www.woodside.com/careers", "industry": "Energy", "size": "Large"},
            {"company_name": "Santos", "career_url": "https://www.santos.com/careers/", "industry": "Energy", "size": "Large"},
            
            # Aviation & Transport
            {"company_name": "Qantas", "career_url": "https://www.qantas.com/au/en/careers.html", "industry": "Aviation", "size": "Large"},
            {"company_name": "Virgin Australia", "career_url": "https://careers.virginaustralia.com/", "industry": "Aviation", "size": "Large"},
            {"company_name": "Sydney Airport", "career_url": "https://www.sydneyairport.com.au/careers", "industry": "Aviation", "size": "Medium"},
            {"company_name": "Melbourne Airport", "career_url": "https://www.melbourneairport.com.au/careers", "industry": "Aviation", "size": "Medium"},
            
            # Healthcare
            {"company_name": "CSL", "career_url": "https://www.csl.com/careers", "industry": "Healthcare", "size": "Large"},
            {"company_name": "Cochlear", "career_url": "https://www.cochlear.com/au/en/careers", "industry": "Healthcare", "size": "Large"},
            {"company_name": "ResMed", "career_url": "https://www.resmed.com/careers", "industry": "Healthcare", "size": "Large"},
            {"company_name": "Ramsay Health Care", "career_url": "https://www.ramsayhealth.com/careers", "industry": "Healthcare", "size": "Large"},
            
            # Construction & Engineering
            {"company_name": "Lendlease", "career_url": "https://www.lendlease.com/careers/", "industry": "Construction", "size": "Large"},
            {"company_name": "CIMIC Group", "career_url": "https://www.cimic.com.au/careers", "industry": "Construction", "size": "Large"},
            {"company_name": "Downer Group", "career_url": "https://www.downergroup.com/careers", "industry": "Construction", "size": "Large"},
            {"company_name": "John Holland", "career_url": "https://www.johnholland.com.au/careers", "industry": "Construction", "size": "Large"},
            
            # Professional Services
            {"company_name": "Deloitte Australia", "career_url": "https://www2.deloitte.com/au/en/careers.html", "industry": "Professional Services", "size": "Large"},
            {"company_name": "PwC Australia", "career_url": "https://www.pwc.com.au/careers.html", "industry": "Professional Services", "size": "Large"},
            {"company_name": "EY Australia", "career_url": "https://www.ey.com/en_au/careers", "industry": "Professional Services", "size": "Large"},
            {"company_name": "KPMG Australia", "career_url": "https://home.kpmg/au/en/home/careers.html", "industry": "Professional Services", "size": "Large"},
            
            # Government & Public Sector
            {"company_name": "Australian Public Service", "career_url": "https://www.apsjobs.gov.au/", "industry": "Government", "size": "Large"},
            {"company_name": "NSW Government", "career_url": "https://www.iworkfor.nsw.gov.au/", "industry": "Government", "size": "Large"},
            {"company_name": "Victorian Government", "career_url": "https://careers.vic.gov.au/", "industry": "Government", "size": "Large"},
            {"company_name": "Queensland Government", "career_url": "https://smartjobs.qld.gov.au/", "industry": "Government", "size": "Large"},
            
            # Media & Entertainment
            {"company_name": "News Corp Australia", "career_url": "https://www.newscorpaustralia.com/careers", "industry": "Media", "size": "Large"},
            {"company_name": "Nine Entertainment", "career_url": "https://www.nine.com.au/careers", "industry": "Media", "size": "Large"},
            {"company_name": "Seven West Media", "career_url": "https://www.sevenwestmedia.com.au/careers", "industry": "Media", "size": "Large"},
            {"company_name": "ABC", "career_url": "https://www.abc.net.au/careers/", "industry": "Media", "size": "Large"},
            
            # Insurance
            {"company_name": "IAG", "career_url": "https://www.iag.com.au/careers", "industry": "Insurance", "size": "Large"},
            {"company_name": "Suncorp", "career_url": "https://www.suncorp.com.au/careers", "industry": "Insurance", "size": "Large"},
            {"company_name": "QBE Insurance", "career_url": "https://www.qbe.com/au/careers", "industry": "Insurance", "size": "Large"},
            
            # Education
            {"company_name": "University of Sydney", "career_url": "https://www.sydney.edu.au/careers/", "industry": "Education", "size": "Large"},
            {"company_name": "University of Melbourne", "career_url": "https://about.unimelb.edu.au/careers", "industry": "Education", "size": "Large"},
            {"company_name": "University of Queensland", "career_url": "https://www.uq.edu.au/careers", "industry": "Education", "size": "Large"},
            {"company_name": "Monash University", "career_url": "https://www.monash.edu/careers", "industry": "Education", "size": "Large"},
            
            # Food & Beverage
            {"company_name": "Coca-Cola Amatil", "career_url": "https://www.ccamatil.com/careers", "industry": "Food & Beverage", "size": "Large"},
            {"company_name": "Lion", "career_url": "https://www.lionco.com/careers", "industry": "Food & Beverage", "size": "Large"},
            {"company_name": "Treasury Wine Estates", "career_url": "https://www.tweglobal.com/careers", "industry": "Food & Beverage", "size": "Large"},
            
            # Real Estate
            {"company_name": "REA Group", "career_url": "https://www.rea-group.com/careers/", "industry": "Real Estate", "size": "Large"},
            {"company_name": "Domain", "career_url": "https://www.domain.com.au/careers", "industry": "Real Estate", "size": "Medium"},
            {"company_name": "Stockland", "career_url": "https://www.stockland.com.au/careers", "industry": "Real Estate", "size": "Large"},
            
            # Telecommunications
            {"company_name": "TPG Telecom", "career_url": "https://www.tpg.com.au/careers", "industry": "Telecommunications", "size": "Large"},
            {"company_name": "Vocus Group", "career_url": "https://www.vocus.com.au/careers", "industry": "Telecommunications", "size": "Medium"},
            
            # Utilities
            {"company_name": "AGL Energy", "career_url": "https://www.agl.com.au/careers", "industry": "Utilities", "size": "Large"},
            {"company_name": "Origin Energy", "career_url": "https://www.originenergy.com.au/careers", "industry": "Utilities", "size": "Large"},
            {"company_name": "EnergyAustralia", "career_url": "https://www.energyaustralia.com.au/careers", "industry": "Utilities", "size": "Large"},
            
            # Manufacturing
            {"company_name": "BlueScope Steel", "career_url": "https://www.bluescope.com/careers", "industry": "Manufacturing", "size": "Large"},
            {"company_name": "Amcor", "career_url": "https://www.amcor.com/careers", "industry": "Manufacturing", "size": "Large"},
            {"company_name": "Brambles", "career_url": "https://www.brambles.com/careers", "industry": "Manufacturing", "size": "Large"},
            
            # Agriculture
            {"company_name": "Elders", "career_url": "https://www.elders.com.au/careers", "industry": "Agriculture", "size": "Large"},
            {"company_name": "GrainCorp", "career_url": "https://www.graincorp.com.au/careers", "industry": "Agriculture", "size": "Large"},
            {"company_name": "Costa Group", "career_url": "https://www.costagroup.com.au/careers", "industry": "Agriculture", "size": "Large"},
            
            # Tourism & Hospitality
            {"company_name": "Crown Resorts", "career_url": "https://www.crownresorts.com.au/careers", "industry": "Tourism", "size": "Large"},
            {"company_name": "Accor", "career_url": "https://www.accor.com/careers", "industry": "Tourism", "size": "Large"},
            {"company_name": "Flight Centre", "career_url": "https://www.flightcentre.com.au/careers", "industry": "Tourism", "size": "Large"},
            
            # Logistics & Transport
            {"company_name": "Toll Group", "career_url": "https://www.tollgroup.com/careers", "industry": "Logistics", "size": "Large"},
            {"company_name": "Linfox", "career_url": "https://www.linfox.com/careers", "industry": "Logistics", "size": "Large"},
            {"company_name": "Aurizon", "career_url": "https://www.aurizon.com.au/careers", "industry": "Logistics", "size": "Large"},
            
            # Technology Startups & Scale-ups
            {"company_name": "Airwallex", "career_url": "https://www.airwallex.com/careers", "industry": "Technology", "size": "Medium"},
            {"company_name": "SafetyCulture", "career_url": "https://www.safetyculture.com/careers", "industry": "Technology", "size": "Medium"},
            {"company_name": "Culture Amp", "career_url": "https://www.cultureamp.com/careers", "industry": "Technology", "size": "Medium"},
            {"company_name": "Atlassian", "career_url": "https://www.atlassian.com/careers", "industry": "Technology", "size": "Large"},
            {"company_name": "Canva", "career_url": "https://www.canva.com/careers/", "industry": "Technology", "size": "Large"},
            
            # Additional Large Employers
            {"company_name": "Wesfarmers", "career_url": "https://www.wesfarmers.com.au/careers", "industry": "Retail", "size": "Large"},
            {"company_name": "Woolworths Group", "career_url": "https://www.woolworthsgroup.com.au/page/careers/", "industry": "Retail", "size": "Large"},
            {"company_name": "Coles Group", "career_url": "https://www.colesgroup.com.au/careers", "industry": "Retail", "size": "Large"},
            {"company_name": "Bunnings", "career_url": "https://www.bunnings.com.au/careers", "industry": "Retail", "size": "Large"},
            {"company_name": "Officeworks", "career_url": "https://www.officeworks.com.au/careers", "industry": "Retail", "size": "Medium"},
            
            # More Technology Companies
            {"company_name": "Xero", "career_url": "https://www.xero.com/careers/", "industry": "Technology", "size": "Large"},
            {"company_name": "WiseTech Global", "career_url": "https://www.wisetechglobal.com/careers", "industry": "Technology", "size": "Large"},
            {"company_name": "Appen", "career_url": "https://www.appen.com/careers", "industry": "Technology", "size": "Medium"},
            {"company_name": "Seek", "career_url": "https://www.seek.com.au/careers", "industry": "Technology", "size": "Large"},
            {"company_name": "REA Group", "career_url": "https://www.rea-group.com/careers/", "industry": "Technology", "size": "Large"},
            
            # Healthcare & Pharmaceuticals
            {"company_name": "CSL Limited", "career_url": "https://www.csl.com/careers", "industry": "Healthcare", "size": "Large"},
            {"company_name": "Cochlear Limited", "career_url": "https://www.cochlear.com/au/en/careers", "industry": "Healthcare", "size": "Large"},
            {"company_name": "ResMed", "career_url": "https://www.resmed.com/careers", "industry": "Healthcare", "size": "Large"},
            {"company_name": "Ramsay Health Care", "career_url": "https://www.ramsayhealth.com/careers", "industry": "Healthcare", "size": "Large"},
            {"company_name": "Healius", "career_url": "https://www.healius.com.au/careers", "industry": "Healthcare", "size": "Large"},
            
            # More Mining & Resources
            {"company_name": "BHP Group", "career_url": "https://www.bhp.com/careers", "industry": "Mining", "size": "Large"},
            {"company_name": "Rio Tinto", "career_url": "https://www.riotinto.com/careers", "industry": "Mining", "size": "Large"},
            {"company_name": "Fortescue Metals Group", "career_url": "https://www.fmgl.com.au/careers", "industry": "Mining", "size": "Large"},
            {"company_name": "Woodside Energy", "career_url": "https://www.woodside.com/careers", "industry": "Energy", "size": "Large"},
            {"company_name": "Santos", "career_url": "https://www.santos.com/careers/", "industry": "Energy", "size": "Large"},
            {"company_name": "Origin Energy", "career_url": "https://www.originenergy.com.au/careers", "industry": "Energy", "size": "Large"},
            {"company_name": "AGL Energy", "career_url": "https://www.agl.com.au/careers", "industry": "Energy", "size": "Large"},
            
            # More Construction & Engineering
            {"company_name": "Lendlease", "career_url": "https://www.lendlease.com/careers/", "industry": "Construction", "size": "Large"},
            {"company_name": "CIMIC Group", "career_url": "https://www.cimic.com.au/careers", "industry": "Construction", "size": "Large"},
            {"company_name": "Downer Group", "career_url": "https://www.downergroup.com/careers", "industry": "Construction", "size": "Large"},
            {"company_name": "John Holland", "career_url": "https://www.johnholland.com.au/careers", "industry": "Construction", "size": "Large"},
            {"company_name": "CPB Contractors", "career_url": "https://www.cpb.com.au/careers", "industry": "Construction", "size": "Large"},
            
            # More Professional Services
            {"company_name": "Deloitte Australia", "career_url": "https://www2.deloitte.com/au/en/careers.html", "industry": "Professional Services", "size": "Large"},
            {"company_name": "PwC Australia", "career_url": "https://www.pwc.com.au/careers.html", "industry": "Professional Services", "size": "Large"},
            {"company_name": "EY Australia", "career_url": "https://www.ey.com/en_au/careers", "industry": "Professional Services", "size": "Large"},
            {"company_name": "KPMG Australia", "career_url": "https://home.kpmg/au/en/home/careers.html", "industry": "Professional Services", "size": "Large"},
            {"company_name": "Accenture Australia", "career_url": "https://www.accenture.com/au-en/careers", "industry": "Professional Services", "size": "Large"},
            
            # More Government & Public Sector
            {"company_name": "Australian Public Service", "career_url": "https://www.apsjobs.gov.au/", "industry": "Government", "size": "Large"},
            {"company_name": "NSW Government", "career_url": "https://www.iworkfor.nsw.gov.au/", "industry": "Government", "size": "Large"},
            {"company_name": "Victorian Government", "career_url": "https://careers.vic.gov.au/", "industry": "Government", "size": "Large"},
            {"company_name": "Queensland Government", "career_url": "https://smartjobs.qld.gov.au/", "industry": "Government", "size": "Large"},
            {"company_name": "Western Australian Government", "career_url": "https://www.jobs.wa.gov.au/", "industry": "Government", "size": "Large"},
            {"company_name": "South Australian Government", "career_url": "https://www.iworkfor.sa.gov.au/", "industry": "Government", "size": "Large"},
            {"company_name": "Tasmanian Government", "career_url": "https://www.jobs.tas.gov.au/", "industry": "Government", "size": "Large"},
            {"company_name": "Northern Territory Government", "career_url": "https://www.jobs.nt.gov.au/", "industry": "Government", "size": "Large"},
            {"company_name": "ACT Government", "career_url": "https://www.jobs.act.gov.au/", "industry": "Government", "size": "Large"},
            
            # More Media & Entertainment
            {"company_name": "News Corp Australia", "career_url": "https://www.newscorpaustralia.com/careers", "industry": "Media", "size": "Large"},
            {"company_name": "Nine Entertainment", "career_url": "https://www.nine.com.au/careers", "industry": "Media", "size": "Large"},
            {"company_name": "Seven West Media", "career_url": "https://www.sevenwestmedia.com.au/careers", "industry": "Media", "size": "Large"},
            {"company_name": "ABC", "career_url": "https://www.abc.net.au/careers/", "industry": "Media", "size": "Large"},
            {"company_name": "SBS", "career_url": "https://www.sbs.com.au/careers", "industry": "Media", "size": "Large"},
            {"company_name": "Foxtel", "career_url": "https://www.foxtel.com.au/careers", "industry": "Media", "size": "Large"},
            
            # More Insurance
            {"company_name": "IAG", "career_url": "https://www.iag.com.au/careers", "industry": "Insurance", "size": "Large"},
            {"company_name": "Suncorp", "career_url": "https://www.suncorp.com.au/careers", "industry": "Insurance", "size": "Large"},
            {"company_name": "QBE Insurance", "career_url": "https://www.qbe.com/au/careers", "industry": "Insurance", "size": "Large"},
            {"company_name": "Allianz Australia", "career_url": "https://www.allianz.com.au/careers", "industry": "Insurance", "size": "Large"},
            {"company_name": "Medibank", "career_url": "https://www.medibank.com.au/careers", "industry": "Insurance", "size": "Large"},
            
            # More Education
            {"company_name": "University of Sydney", "career_url": "https://www.sydney.edu.au/careers/", "industry": "Education", "size": "Large"},
            {"company_name": "University of Melbourne", "career_url": "https://about.unimelb.edu.au/careers", "industry": "Education", "size": "Large"},
            {"company_name": "University of Queensland", "career_url": "https://www.uq.edu.au/careers", "industry": "Education", "size": "Large"},
            {"company_name": "Monash University", "career_url": "https://www.monash.edu/careers", "industry": "Education", "size": "Large"},
            {"company_name": "University of New South Wales", "career_url": "https://www.unsw.edu.au/careers", "industry": "Education", "size": "Large"},
            {"company_name": "Australian National University", "career_url": "https://www.anu.edu.au/careers", "industry": "Education", "size": "Large"},
            {"company_name": "University of Western Australia", "career_url": "https://www.uwa.edu.au/careers", "industry": "Education", "size": "Large"},
            {"company_name": "University of Adelaide", "career_url": "https://www.adelaide.edu.au/careers", "industry": "Education", "size": "Large"},
            {"company_name": "University of Tasmania", "career_url": "https://www.utas.edu.au/careers", "industry": "Education", "size": "Large"},
            {"company_name": "Griffith University", "career_url": "https://www.griffith.edu.au/careers", "industry": "Education", "size": "Large"},
            
            # More Food & Beverage
            {"company_name": "Coca-Cola Amatil", "career_url": "https://www.ccamatil.com/careers", "industry": "Food & Beverage", "size": "Large"},
            {"company_name": "Lion", "career_url": "https://www.lionco.com/careers", "industry": "Food & Beverage", "size": "Large"},
            {"company_name": "Treasury Wine Estates", "career_url": "https://www.tweglobal.com/careers", "industry": "Food & Beverage", "size": "Large"},
            {"company_name": "Fonterra", "career_url": "https://www.fonterra.com/au/en/careers.html", "industry": "Food & Beverage", "size": "Large"},
            {"company_name": "Nestle Australia", "career_url": "https://www.nestle.com.au/careers", "industry": "Food & Beverage", "size": "Large"},
            
            # More Real Estate
            {"company_name": "REA Group", "career_url": "https://www.rea-group.com/careers/", "industry": "Real Estate", "size": "Large"},
            {"company_name": "Domain", "career_url": "https://www.domain.com.au/careers", "industry": "Real Estate", "size": "Medium"},
            {"company_name": "Stockland", "career_url": "https://www.stockland.com.au/careers", "industry": "Real Estate", "size": "Large"},
            {"company_name": "Mirvac", "career_url": "https://www.mirvac.com/careers", "industry": "Real Estate", "size": "Large"},
            {"company_name": "GPT Group", "career_url": "https://www.gpt.com.au/careers", "industry": "Real Estate", "size": "Large"},
            
            # More Telecommunications
            {"company_name": "Telstra", "career_url": "https://www.telstra.com.au/careers", "industry": "Telecommunications", "size": "Large"},
            {"company_name": "Optus", "career_url": "https://www.optus.com.au/about/careers", "industry": "Telecommunications", "size": "Large"},
            {"company_name": "TPG Telecom", "career_url": "https://www.tpg.com.au/careers", "industry": "Telecommunications", "size": "Large"},
            {"company_name": "Vocus Group", "career_url": "https://www.vocus.com.au/careers", "industry": "Telecommunications", "size": "Medium"},
            {"company_name": "iiNet", "career_url": "https://www.iinet.net.au/careers", "industry": "Telecommunications", "size": "Medium"},
            
            # More Utilities
            {"company_name": "AGL Energy", "career_url": "https://www.agl.com.au/careers", "industry": "Utilities", "size": "Large"},
            {"company_name": "Origin Energy", "career_url": "https://www.originenergy.com.au/careers", "industry": "Utilities", "size": "Large"},
            {"company_name": "EnergyAustralia", "career_url": "https://www.energyaustralia.com.au/careers", "industry": "Utilities", "size": "Large"},
            {"company_name": "Ausgrid", "career_url": "https://www.ausgrid.com.au/careers", "industry": "Utilities", "size": "Large"},
            {"company_name": "Endeavour Energy", "career_url": "https://www.endeavourenergy.com.au/careers", "industry": "Utilities", "size": "Large"},
            
            # More Manufacturing
            {"company_name": "BlueScope Steel", "career_url": "https://www.bluescope.com/careers", "industry": "Manufacturing", "size": "Large"},
            {"company_name": "Amcor", "career_url": "https://www.amcor.com/careers", "industry": "Manufacturing", "size": "Large"},
            {"company_name": "Brambles", "career_url": "https://www.brambles.com/careers", "industry": "Manufacturing", "size": "Large"},
            {"company_name": "Orica", "career_url": "https://www.orica.com/careers", "industry": "Manufacturing", "size": "Large"},
            {"company_name": "Incitec Pivot", "career_url": "https://www.incitecpivot.com.au/careers", "industry": "Manufacturing", "size": "Large"},
            
            # More Agriculture
            {"company_name": "Elders", "career_url": "https://www.elders.com.au/careers", "industry": "Agriculture", "size": "Large"},
            {"company_name": "GrainCorp", "career_url": "https://www.graincorp.com.au/careers", "industry": "Agriculture", "size": "Large"},
            {"company_name": "Costa Group", "career_url": "https://www.costagroup.com.au/careers", "industry": "Agriculture", "size": "Large"},
            {"company_name": "Ruralco", "career_url": "https://www.ruralco.com.au/careers", "industry": "Agriculture", "size": "Medium"},
            {"company_name": "Landmark", "career_url": "https://www.landmark.com.au/careers", "industry": "Agriculture", "size": "Medium"},
            
            # More Tourism & Hospitality
            {"company_name": "Crown Resorts", "career_url": "https://www.crownresorts.com.au/careers", "industry": "Tourism", "size": "Large"},
            {"company_name": "Accor", "career_url": "https://www.accor.com/careers", "industry": "Tourism", "size": "Large"},
            {"company_name": "Flight Centre", "career_url": "https://www.flightcentre.com.au/careers", "industry": "Tourism", "size": "Large"},
            {"company_name": "Webjet", "career_url": "https://www.webjet.com.au/careers", "industry": "Tourism", "size": "Medium"},
            {"company_name": "Expedia", "career_url": "https://www.expedia.com.au/careers", "industry": "Tourism", "size": "Large"},
            
            # More Logistics & Transport
            {"company_name": "Toll Group", "career_url": "https://www.tollgroup.com/careers", "industry": "Logistics", "size": "Large"},
            {"company_name": "Linfox", "career_url": "https://www.linfox.com/careers", "industry": "Logistics", "size": "Large"},
            {"company_name": "Aurizon", "career_url": "https://www.aurizon.com.au/careers", "industry": "Logistics", "size": "Large"},
            {"company_name": "Asciano", "career_url": "https://www.asciano.com.au/careers", "industry": "Logistics", "size": "Large"},
            {"company_name": "Qube Holdings", "career_url": "https://www.qube.com.au/careers", "industry": "Logistics", "size": "Large"},
        ]
        
        # Create DataFrame and save to CSV
        df = pd.DataFrame(companies_data)
        df.to_csv(self.csv_file, index=False)
        logger.info(f"✅ Created sample companies CSV with {len(companies_data)} companies")
    
    def load_companies_from_csv(self) -> List[Dict[str, Any]]:
        """
        Load companies from CSV file.
        
        Returns:
            List of company dictionaries
        """
        # Create sample file if it doesn't exist
        self.create_sample_companies_csv()
        
        try:
            df = pd.read_csv(self.csv_file)
            companies = df.to_dict('records')
            logger.info(f"✅ Loaded {len(companies)} companies from {self.csv_file}")
            return companies
        except Exception as e:
            logger.error(f"❌ Failed to load companies from CSV: {e}")
            return []
    
    async def load_companies_to_database(self) -> List[Dict[str, Any]]:
        """
        Load companies from CSV and insert into database.
        
        Returns:
            List of company dictionaries
        """
        companies = self.load_companies_from_csv()
        
        if not companies:
            return []
        
        # Insert companies into database
        for company in companies:
            try:
                await db_manager.insert_company(company)
            except Exception as e:
                logger.warning(f"⚠️ Failed to insert company {company.get('company_name', 'Unknown')}: {e}")
        
        logger.info(f"✅ Loaded {len(companies)} companies into database")
        return companies
    
    def get_companies_by_industry(self, industry: str) -> List[Dict[str, Any]]:
        """
        Get companies filtered by industry.
        
        Args:
            industry: Industry name to filter by
            
        Returns:
            List of company dictionaries
        """
        companies = self.load_companies_from_csv()
        return [c for c in companies if c.get('industry', '').lower() == industry.lower()]
    
    def get_companies_by_size(self, size: str) -> List[Dict[str, Any]]:
        """
        Get companies filtered by size.
        
        Args:
            size: Company size to filter by (Small, Medium, Large)
            
        Returns:
            List of company dictionaries
        """
        companies = self.load_companies_from_csv()
        return [c for c in companies if c.get('size', '').lower() == size.lower()]
    
    def get_company_statistics(self) -> Dict[str, Any]:
        """
        Get statistics about loaded companies.
        
        Returns:
            Dictionary with company statistics
        """
        companies = self.load_companies_from_csv()
        
        if not companies:
            return {}
        
        # Count by industry
        industry_counts = {}
        size_counts = {}
        
        for company in companies:
            industry = company.get('industry', 'Unknown')
            size = company.get('size', 'Unknown')
            
            industry_counts[industry] = industry_counts.get(industry, 0) + 1
            size_counts[size] = size_counts.get(size, 0) + 1
        
        return {
            'total_companies': len(companies),
            'by_industry': industry_counts,
            'by_size': size_counts
        }


# Global company loader instance
company_loader = CompanyLoader()

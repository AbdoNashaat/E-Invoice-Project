from lxml import etree
from schemas import InvoicePayload

def generate_ubl_invoice(invoice: InvoicePayload) -> bytes:
    """
    Transforms an internal JSON payload into a strictly formatted UBL 2.1 XML structure.
    """
    nsmap = {
        None: "urn:oasis:names:specification:ubl:schema:xsd:Invoice-2",
        "cac": "urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2",
        "cbc": "urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2"
    }
    
    cbc = "{urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2}"
    cac = "{urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2}"
    
    # Root Element
    root = etree.Element("{urn:oasis:names:specification:ubl:schema:xsd:Invoice-2}Invoice", nsmap=nsmap)
    
    # Basic Information
    etree.SubElement(root, f"{cbc}ID").text = str(invoice.invoice_id)
    etree.SubElement(root, f"{cbc}IssueDate").text = invoice.issue_date.isoformat()
    # E.g., 388 represents a Standard Tax Invoice in UBL
    etree.SubElement(root, f"{cbc}InvoiceTypeCode", name="0111010").text = "388"
    etree.SubElement(root, f"{cbc}DocumentCurrencyCode").text = "SAR"
    
    # AccountingSupplierParty
    supplier_party = etree.SubElement(root, f"{cac}AccountingSupplierParty")
    party = etree.SubElement(supplier_party, f"{cac}Party")
    tax_scheme = etree.SubElement(party, f"{cac}PartyTaxScheme")
    etree.SubElement(tax_scheme, f"{cbc}CompanyID").text = invoice.supplier_vat_number
    scheme = etree.SubElement(tax_scheme, f"{cac}TaxScheme")
    etree.SubElement(scheme, f"{cbc}ID").text = "VAT"
    
    # AccountingCustomerParty
    customer_party = etree.SubElement(root, f"{cac}AccountingCustomerParty")
    c_party = etree.SubElement(customer_party, f"{cac}Party")
    if invoice.customer_vat_number:
        c_tax_scheme = etree.SubElement(c_party, f"{cac}PartyTaxScheme")
        etree.SubElement(c_tax_scheme, f"{cbc}CompanyID").text = invoice.customer_vat_number
        c_scheme = etree.SubElement(c_tax_scheme, f"{cac}TaxScheme")
        etree.SubElement(c_scheme, f"{cbc}ID").text = "VAT"
        
    # TaxTotal
    tax_total = etree.SubElement(root, f"{cac}TaxTotal")
    etree.SubElement(tax_total, f"{cbc}TaxAmount", currencyID="SAR").text = f"{invoice.total_tax_amount:.2f}"
        
    # LegalMonetaryTotal
    legal_total = etree.SubElement(root, f"{cac}LegalMonetaryTotal")
    etree.SubElement(legal_total, f"{cbc}LineExtensionAmount", currencyID="SAR").text = f"{invoice.total_amount_excluding_tax:.2f}"
    etree.SubElement(legal_total, f"{cbc}TaxExclusiveAmount", currencyID="SAR").text = f"{invoice.total_amount_excluding_tax:.2f}"
    etree.SubElement(legal_total, f"{cbc}TaxInclusiveAmount", currencyID="SAR").text = f"{invoice.total_amount_including_tax:.2f}"
    etree.SubElement(legal_total, f"{cbc}PayableAmount", currencyID="SAR").text = f"{invoice.total_amount_including_tax:.2f}"

    # InvoiceLine items
    for index, item in enumerate(invoice.items, start=1):
        line = etree.SubElement(root, f"{cac}InvoiceLine")
        etree.SubElement(line, f"{cbc}ID").text = str(index)
        etree.SubElement(line, f"{cbc}InvoicedQuantity", unitCode="PCE").text = f"{item.quantity:.2f}"
        etree.SubElement(line, f"{cbc}LineExtensionAmount", currencyID="SAR").text = f"{(item.quantity * item.unit_price):.2f}"
        
        # Item specifics
        item_element = etree.SubElement(line, f"{cac}Item")
        etree.SubElement(item_element, f"{cbc}Name").text = item.item_name
        
        # Price specifics
        price_element = etree.SubElement(line, f"{cac}Price")
        etree.SubElement(price_element, f"{cbc}PriceAmount", currencyID="SAR").text = f"{item.unit_price:.2f}"
        
    return etree.tostring(root, pretty_print=True, xml_declaration=True, encoding="UTF-8")

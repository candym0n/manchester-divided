import xml.etree.ElementTree as ET

# Extract raw inner text from XML element, getting rid of indentation
def clean_script_text(element: ET.Element) -> str:
    if element.text is None: # Check if there is no text
        return ""

    # Count the number of leading spaces (since elements are usually indented very much so)
    lines = element.text.splitlines()
    base_indent = None
    for line in lines:
        if line.strip():
            base_indent = len(line) - len(line.lstrip())
            break

    # Remove the leading spaces from each line and concatenate them together
    cleaned_lines = []
    for line in lines:
        if base_indent is not None and line.startswith(" " * base_indent):
            cleaned_lines.append(line[base_indent:])
        else:
            cleaned_lines.append(line.strip())
        
    return "\n".join(cleaned_lines).strip()

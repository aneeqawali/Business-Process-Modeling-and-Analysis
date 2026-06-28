import xml.etree.ElementTree as ET
import os
import random

# -------------------------------------------------------
# ENHANCED PARSER: Count all BPMN elements
# -------------------------------------------------------
def parse_xpdl(file_path):
    tree = ET.parse(file_path)
    root = tree.getroot()

    ns = {'xpdl': root.tag.split('}')[0].strip('{')}

    # Count Activities (Tasks)
    all_activities = root.findall('.//xpdl:Activity', ns)
    tasks = 0
    user_tasks = 0
    service_tasks = 0
    script_tasks = 0
    manual_tasks = 0
    sub_processes = 0
    
    for activity in all_activities:
        impl = activity.find('xpdl:Implementation', ns)
        if impl is not None:
            if impl.find('xpdl:Task', ns) is not None:
                tasks += 1
                task = impl.find('xpdl:Task', ns)
                task_type = task.get('TaskType', '')
                if 'User' in task_type:
                    user_tasks += 1
                elif 'Service' in task_type:
                    service_tasks += 1
                elif 'Script' in task_type:
                    script_tasks += 1
                elif 'Manual' in task_type:
                    manual_tasks += 1
            elif impl.find('xpdl:SubFlow', ns) is not None:
                sub_processes += 1
        else:
            # If no implementation specified, count as task
            if activity.find('xpdl:Route', ns) is None and activity.find('xpdl:Event', ns) is None:
                tasks += 1

    # Count Events
    all_events = root.findall('.//xpdl:Event', ns)
    start_events = len(root.findall('.//xpdl:StartEvent', ns))
    end_events = len(root.findall('.//xpdl:EndEvent', ns))
    intermediate_events = len(all_events) - start_events - end_events

    # Count Gateways
    all_routes = root.findall('.//xpdl:Route', ns)
    exclusive_gateways = 0
    parallel_gateways = 0
    inclusive_gateways = 0
    
    for route in all_routes:
        gateway_type = route.get('GatewayType', 'Exclusive')
        if 'Exclusive' in gateway_type or 'XOR' in gateway_type:
            exclusive_gateways += 1
        elif 'Parallel' in gateway_type or 'AND' in gateway_type:
            parallel_gateways += 1
        elif 'Inclusive' in gateway_type or 'OR' in gateway_type:
            inclusive_gateways += 1

    # Count Data Objects
    data_objects = len(root.findall('.//xpdl:DataObject', ns))
    data_inputs = len(root.findall('.//xpdl:DataInput', ns))
    data_outputs = len(root.findall('.//xpdl:DataOutput', ns))

    # Count Artifacts
    all_artifacts = root.findall('.//xpdl:Artifact', ns)
    annotations = 0
    groups = 0
    
    for artifact in all_artifacts:
        art_type = artifact.get('ArtifactType', '')
        if 'Annotation' in art_type:
            annotations += 1
        elif 'Group' in art_type:
            groups += 1

    # Count Connecting Objects
    sequence_flows = len(root.findall('.//xpdl:Transition', ns))
    message_flows = len(root.findall('.//xpdl:MessageFlow', ns))
    associations = len(root.findall('.//xpdl:Association', ns))

    # Count Swimlanes
    # Count only visible pools
    pools_all = root.findall('.//xpdl:Pool', ns)
    pools = sum(1 for p in pools_all if p.get('BoundaryVisible', 'true') == 'true')
    
    lanes = len(root.findall('.//xpdl:Lane', ns))

    counts = {
        "BPMN_Model_Elements": {
            "Total_Events": len(all_events),
            "  Start_Events": start_events,
            "  Intermediate_Events": intermediate_events,
            "  End_Events": end_events,
            
            "Total_Activities": len(all_activities),
            "  Tasks": tasks,
            "    User_Tasks": user_tasks,
            "    Service_Tasks": service_tasks,
            "    Script_Tasks": script_tasks,
            "    Manual_Tasks": manual_tasks,
            "  Sub_Processes": sub_processes,
            
            "Total_Gateways": len(all_routes),
            "  Exclusive_Gateways_XOR": exclusive_gateways,
            "  Parallel_Gateways_AND": parallel_gateways,
            "  Inclusive_Gateways_OR": inclusive_gateways,
            
            "Total_Artifacts": len(all_artifacts) + data_objects + data_inputs + data_outputs,
            "  Data_Objects": data_objects,
            "  Data_Inputs": data_inputs,
            "  Data_Outputs": data_outputs,
            "  Groups": groups,
            "  Annotations": annotations,
            
            "Total_Connecting_Objects": sequence_flows + message_flows + associations,
            "  Sequence_Flows": sequence_flows,
            "  Message_Flows": message_flows,
            "  Associations": associations,
            
            "Total_Swimlanes": pools + lanes,
            "  Pools": pools,
            "  Lanes": lanes
        }
    }

    return counts, ns, root, tree

# -------------------------------------------------------
# FUNCTION 1: Add Duration for Each <Activity>
# -------------------------------------------------------
def addActivityTime(file_path, ns, root, tree):
    print(f"\nProcessing file for durations: {file_path}")

    activities = root.findall(".//xpdl:Activity", ns)
    if not activities:
        print("No <Activity> elements found!")
        return None

    mode = input("Enter '1' for manual input OR '2' for random durations (5–15 min): ")

    for activity in activities:
        act_name = activity.get("Name", "Unnamed Activity")

        if mode == "1":
            while True:
                try:
                    duration = int(input(f"Enter duration (minutes) for activity '{act_name}': "))
                    if duration <= 0:
                        print("Duration must be positive.")
                        continue
                    break
                except:
                    print("Invalid input. Enter numbers only.")
        else:
            duration = random.randint(5, 15)

        ext_attrs = activity.find("xpdl:ExtendedAttributes", ns)
        if ext_attrs is None:
            ext_attrs = ET.SubElement(activity, f"{{{ns['xpdl']}}}ExtendedAttributes")

        ET.SubElement(
            ext_attrs,
            f"{{{ns['xpdl']}}}ExtendedAttribute",
            {"Name": "Duration", "Value": str(duration)}
        )

    output_file = file_path.replace(".xpdl", "_modified.xpdl")
    tree.write(output_file, encoding="UTF-8", xml_declaration=True)
    print(f"✔ Modified XPDL saved as: {output_file}")
    return output_file

# -------------------------------------------------------
# FUNCTION 2: Calculate TOTAL CYCLE TIME
# -------------------------------------------------------
def calculateCT(modified_xpdl):
    print(f"\nCalculating Cycle Time from: {modified_xpdl}")
    tree = ET.parse(modified_xpdl)
    root = tree.getroot()
    ns = {'xpdl': root.tag.split('}')[0].strip('{')}

    total_time = 0
    for activity in root.findall(".//xpdl:Activity", ns):
        ext_attrs = activity.find("xpdl:ExtendedAttributes", ns)
        if ext_attrs is not None:
            for attr in ext_attrs.findall("xpdl:ExtendedAttribute", ns):
                if attr.get("Name") == "Duration":
                    total_time += int(attr.get("Value"))

    print(f"✔ TOTAL CYCLE TIME = {total_time} minutes")
    return total_time

# -------------------------------------------------------
# ENHANCED DISPLAY FUNCTION
# -------------------------------------------------------
def display_counts(counts):
    print("\nBPMN_Model_Elements:")
    for category, value in counts["BPMN_Model_Elements"].items():
        if isinstance(value, dict):
            print(f"  {category}:")
            for sub_key, sub_value in value.items():
                print(f"    {sub_key}: {sub_value}")
        else:
            indent = "  " if not category.startswith("  ") else ""
            print(f"{indent}{category}: {value}")

# -------------------------------------------------------
# MAIN EXECUTION
# -------------------------------------------------------
if __name__ == "__main__":
    XPDL_FOLDER = "."

    # Only pick original XPDL files (ignore already modified ones)
    xpdl_files = [f for f in os.listdir(XPDL_FOLDER) if f.endswith(".xpdl") and "_modified" not in f]

    for file_name in xpdl_files:
        full_path = os.path.join(XPDL_FOLDER, file_name)

        print("\n" + "="*50)
        print(f"Parsing: {file_name}")
        print("="*50)

        counts, ns, root, tree = parse_xpdl(full_path)
        display_counts(counts)

        modified_file = addActivityTime(full_path, ns, root, tree)
        if modified_file:
            calculateCT(modified_file)


from datetime import datetime
import json
import os
import re
import time
import pandas as pd
from plotly.subplots import make_subplots
import plotly.graph_objects as go

def extract_format_from_file(file_path, output_file_path, file_name):
    patterns = {
        # 'spawned thread time': r"spawned thread time: (\d+\.\d+)",
        'reactive cmd time': r"time passed (\d+\.\d+)",
        'enforcer time': r"time taken for enforcer in ms: (\d+)"
    }

    extracted_times = []
    enforcer_timestamp_pattern = r"\s*\[Enforcer\] @(\d+)"
    current_timestamp_pattern = r"current time (\d+\.\d+)"

    with open(file_path, 'r') as log_file:
        for line in log_file:
            # Check for enforcer timestamp
            enforcer_match = re.search(current_timestamp_pattern, line)
            current_timestamp = None
            if enforcer_match:
                current_timestamp = float(enforcer_match.group(1))
            
            # Extract times based on patterns
            for key, pattern in patterns.items():
                match = re.search(pattern, line)
                if match:
                    if key == 'enforcer time':
                        time_value = int(match.group(1)) / 1000  # Convert ms to seconds
                        # current_time = float(match.group(2))
                        if isinstance(current_timestamp, float):
                            formatted_time = f"{key.capitalize()} time: {time_value:.6f} seconds, Current time: {current_timestamp:.6f}"
                        else: 
                            formatted_time = f"{key.capitalize()} time: {time_value:.6f} seconds"

                    else:
                        time_value = float(match.group(1))
                        if isinstance(current_timestamp, float):
                            formatted_time = f"{key.capitalize()} time: {time_value:.6f} seconds, Current time: {current_timestamp:.6f}"
                        else: 
                            formatted_time = f"{key.capitalize()} time: {time_value:.6f} seconds"
                   
                    extracted_times.append(formatted_time)
                    break

    # Prepare output file
    current_time = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_file_name = f"extracted_times_{file_name}.txt"
    full_output_path = f"{output_file_path}/{output_file_name}"
    
    # Write extracted times to output file
    with open(full_output_path, 'w') as output_file:
        for time in extracted_times:
            output_file.write(f"{time}\n")
def extract_format_from_dir(dir_path, out_path):
    for filename in os.listdir(dir_path): 
        file_path = os.path.join(dir_path, filename)
        extract_format_from_file(file_path, out_path, filename) 

def process_extracted_dir(dir_path):
    for filename in os.listdir(dir_path):
        file_path = os.path.join(dir_path, filename)
        if 'html' in file_path:
            continue
        df = process_log_file(file_path)
        print("created df")
        fig = create_plot_time(df, filename)
        print("created figure")
        output_file = f"{os.path.splitext(filename)[0]}_plot.html"
        fig.write_html(os.path.join('/mnt/c/Linda_Info/thesis_add/plots/extracted_times', output_file))
        print(f"Created plot for {filename}")

def process_lines(file_path, pattern):
    with open(file_path, 'r') as log_file:
        for line in log_file:
            match = re.search(pattern, line)
            if match:
                time_type, latency, timestamp = match.groups()
                yield int(timestamp), float(latency), time_type.strip()        
def process_log_file(file_path):
    # Updated pattern to capture time and current time
    pattern = r"(.*?) time: (\d+\.\d+) seconds, Current time: (\d+\.\d+)"
    print(f"Starting to read log file: {file_path}")
    
    extracted_data = []
    
    try:
        with open(file_path, 'r') as log_file:
            for line in log_file:
                match = re.search(pattern, line)
                if match:
                    time_type = match.group(1).strip()  # Get the type (e.g., Enforcer time)
                    latency = float(match.group(2))      # Get the latency
                    current_time = float(match.group(3)) # Get the current time
                    extracted_data.append((current_time, latency, time_type))

        # Create DataFrame from extracted data
        df = pd.DataFrame(extracted_data, columns=['Time', 'Latency', 'Type'])
        print(f"Finished reading log file. Total lines processed: {len(df)}")

        if df.empty:
            print("No valid data found in the file.")
            return df

        print(f"DataFrame shape: {df.shape}")
        print(f"DataFrame columns: {df.columns}")
        print(f"Data types of columns: {df.dtypes}")
        print("First few rows of the DataFrame:")
        print(df.head().to_string())
        print("\nValue counts in 'Type' column:")
        print(df['Type'].value_counts().to_string())
        return df

    except IOError as e:
        print(f"Error reading file: {e}")
        return pd.DataFrame()
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        return pd.DataFrame()
#used to extract max enforcer, reactive and spawned time from file extract_time
def process_max_time_file(file_path, map):
    match1 = re.search(r'_(\w+)_\w+\.log', file_path)
    # Use regex to find the part after the last underscore and before '.log'
    match2 = re.search(r'_(\w+)\.log', file_path)
    if match1 and match2:
        match = match1.group(1)
        scenario = match.split('_')[3:]
        scenario = '_'.join(scenario)
        policy = file_path.split('/')[-1].split('_')[-1].split('.')[0]
    pattern = r"(.*?) time: (\d+\.\d+) seconds, Current time: (\d+\.\d+)"
    max_latency_enforcer = -1 
    max_latency_reac = -1
    max_latency_proac = -1
    print(f"Starting to read log file: {file_path}")
    with open(file_path, 'r') as log_file:
        for line in log_file:
            match = re.search(pattern, line)
            if match:
                time_type = match.group(1).strip()  # Get the type (e.g., Enforcer time)
                latency = float(match.group(2))      # Get the latency
                if 'Enforcer' in time_type:
                    max_latency_enforcer = max(max_latency_enforcer, latency)
                elif 'Reactive' in time_type:
                    max_latency_reac = max(max_latency_reac, latency)
                elif 'Spawned' in time_type:
                    max_latency_proac = max(max_latency_proac, latency)
    #TODO: add max latency for each policy and scanario into the map 
    if (policy, scenario) in map:
        max_latency_e, max_latency_r, max_latency_p = map[(policy, scenario)]
        max_latency_enforcer = max(max_latency_e, max_latency_enforcer)
        max_latency_reac = max(max_latency_r, max_latency_reac)
        max_latency_proac = max(max_latency_proac, max_latency_p)
    map.update({(policy, scenario):(max_latency_enforcer, max_latency_reac, max_latency_proac)})
def process_max_time_dir(dir_path):
    map = {}
    for root, dirs, files in os.walk(dir_path):
        for file in files:
            file_path = os.path.join(root, file) 
            process_max_time_file(file_path,map)   
    return map         
#used to create the plot of times for each message and user size
def create_plot_time(df, file_name):
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    colors = {'Enforcer time': 'blue', 'Reactive cmd time': 'red'}
    grouped = df.groupby('Type')

    for time_type, group in grouped:
        print(f"Processing type: {time_type}")
        start_time = time.time()
        
        if group.empty:
            print(f"No data for {time_type}, skipping...")
            continue
        
        fig.add_trace(
            go.Scatter(
                x=group['Time'],
                y=group['Latency'],
                mode='markers+lines',
                name=time_type,
                line=dict(color=colors.get(time_type, 'gray'), width=0.5),
                marker=dict(color=colors.get(time_type, 'gray'), size=2),
            )
        )
        
        end_time = time.time()
        print(f"Time taken for {time_type}: {end_time - start_time:.2f} seconds")

    fig.update_layout(
        title=f"Time Measurements vs Timestamp",
        xaxis_title="Timestamp",
        yaxis_title="Latency [s]",
        legend_title="Measurement Type",
    )
    return fig
def process_dir_max_latency(dir_path):
    all= []
    all_set = {}
    averages= []
    count = {}
    for root, dirs, files in os.walk(dir_path):
        for file in files:
            file_path = os.path.join(root, file) 
            file_name = root.split('/')[-1]
            prop = file_name.split('_')[-1]     
            res = process_file_max_latency(file_path)
            all.append((prop,res))
            if prop in all_set:
                s = all_set[prop]
                for key, val in res.items():
                    averages = []
                    for (t_id, t_value), (s_id, s_value) in zip(s[key], val):
                        average_value = (t_value + s_value) / (count[prop]+1)
                        averages.append((t_id, average_value))
                    all_set[prop].update({key:averages})                        
            else:
                all_set[prop] = res
            if prop in count.keys():
                count[prop] = count[prop]+1
            else:
                count[prop] = 1
            
    averages = {}

    averages = {}

    for key, scenarios in all:
        for scenario, latencies in scenarios.items():
            for identifier, latency in latencies:
                combination_key = f"{key}|{scenario}|{identifier}"
                
                if combination_key not in averages:
                    averages[combination_key] = {'sum': 0, 'count': 0}
                
                averages[combination_key]['sum'] += latency
                averages[combination_key]['count'] += 1

    results = {}
    for combination_key in averages:
        total_sum = averages[combination_key]['sum']
        count = averages[combination_key]['count']
        average_latency = total_sum / count if count > 0 else 0
        
        key, scenario, identifier = combination_key.split('|')
        
        if key not in results:
            results[key] = {}
        if scenario not in results[key]:
            results[key][scenario] = []
        
        results[key][scenario].append((int(identifier), average_latency))
    print(results)
    max_ratio_difference, sc = calculate_max_ratio_difference(results)
    print(f"Maximum ratio difference: {max_ratio_difference:.6f} for sc {sc}")
    plot_in_one_multiple(results, "latency_averages_max")
    average_overhead = calculate_average_overhead(results)
    print(f"Average overhead: {average_overhead:.6f} seconds")

def plot_in_one_multiple(results, filename):
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    colors = ['red', 'blue', 'green', 'orange', 'purple', 'cyan', 'magenta', 'yellow', 
              'pink', 'brown', 'gray', 'olive', 'teal', 'navy', 'maroon', 'lime', 
              'aqua', 'fuchsia', 'silver', 'gold']
    colors_ordered = ['gold', 'darkred', 'crimson', 'fuchsia', 'red', 'cyan', 
                      'aquamarine', 'blue', 'navy', 'olive', 'brown', 'purple', 
                      'gray']
    symbols = ['circle', 'square', 'diamond', 'triangle-down']
    
    idx = 0
    key = ''
    for i, (key, scenarios) in enumerate(results.items()):
        for scenario, data in scenarios.items():
            x, y = zip(*sorted(data))
            color = colors_ordered[idx % len(colors_ordered)]
            fig.add_trace(
                go.Scatter(
                    x=x, 
                    y=y, 
                    mode='lines+markers', 
                    name=f'{key} - {scenario}',
                    line=dict(color=color, width=2),
                    marker=dict(symbol=symbols[i % len(symbols)], size=8)
                )
            )
            idx += 1

    fig.update_layout(
        title='Max latency vs log Database size',
        xaxis_title='Log Database Size (users and messages)',
        yaxis_title='Max latency [s]',
        xaxis_type='log',
        legend_title='Policy - Scenario',
        hovermode='closest'
    )

    fig.update_xaxes(showgrid=True, gridwidth=1, gridcolor='LightGray')
    fig.update_yaxes(showgrid=True, gridwidth=1, gridcolor='LightGray')
    
    output_file = f"{filename}_combined_plot.html"
    fig.write_html(os.path.join('/mnt/c/Linda_Info/thesis_add/plots', output_file))
    print(f"Interactive plot saved as {output_file}")

def plot_in_one(results, filename):
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    colors = ['red', 'blue', 'green', 'orange', 'purple', 'cyan', 'magenta', 'yellow', 
            'pink', 'brown', 'gray', 'olive', 'teal', 'navy', 'maroon', 'lime', 
            'aqua', 'fuchsia', 'silver', 'gold'] 
    colors_ordered = ['gold','darkred','crimson', 'fuchsia',  'red', 'cyan', 'aquamarine','blue', 'navy', 'olive','brown','purple','brown', 'gray',]   
    symbols = ['circle', 'square', 'diamond', 'triangle-down']
    idx = 0
    for i, (subdir_name, result) in enumerate(results):
        for j, (sc, data) in enumerate(result.items()):
            x, y = zip(*sorted(data))
            color = colors[i % len(colors)]
            color = colors_ordered[idx]
            fig.add_trace(
                go.Scatter(
                    x=x, 
                    y=y, 
                    mode='lines+markers', 
                    name=f'{subdir_name} - {sc}',
                    line=dict(color=color, width=2),
                    marker=dict(symbol=symbols[i % len(symbols)], size=8)
                )
            )
            idx+=1
            
  

    fig.update_layout(
        title='Max latency vs log Database size ',
        xaxis_title='log Database Size (users and messages)',
        yaxis_title='Max latency [s]',
        xaxis_type='log',
        legend_title='Policy - Scenario',
        hovermode='closest'
    )

    fig.update_xaxes(showgrid=True, gridwidth=1, gridcolor='LightGray')
    fig.update_yaxes(showgrid=True, gridwidth=1, gridcolor='LightGray')
    
    output_file = f"{filename}_combined_plot.html"
    fig.write_html(os.path.join('/mnt/c/Linda_Info/thesis_add/plots', output_file))
    print(f"Interactive plot saved as {output_file}")

def process_file_max_latency(file_path):
    pattern = r'(\w+),(\d+),(\d+),"(\[[\d\., ]+\])"'
    result = {}
    with open(file_path, 'r') as file:
        next(file)
        for line in file:
            match = re.match(pattern, line.strip())
            if match:
                sc, u, n, times_str = match.groups()
                times = json.loads(times_str)
                max_time = max(times)
                
                key = (sc, int(u), int(n))
                if key not in result:
                    result[key] = []
                result[key].append(max_time)

    final_result = {}
    for (sc, u, n), times in result.items():
        avg_time = sum(times) / len(times)
        if sc not in final_result:
            final_result[sc] = []
        final_result[sc].append((u + n, avg_time))
    return final_result

def plot_max_latency(result, filename):
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    colors = ['blue', 'green', 'red', 'cyan', 'magenta', 'yellow', 'black']
    symbols = ['circle', 'square', 'diamond', 'cross', 'x', 'triangle-up', 'triangle-down']

    for i, (sc, data) in enumerate(result.items()):
        x, y = zip(*sorted(data))
        fig.add_trace(
            go.Scatter(
                x=x, 
                y=y, 
                mode='lines+markers',
                name=sc,
                line=dict(color=colors[i % len(colors)]),
                marker=dict(symbol=symbols[i % len(symbols)], size=8)
            )
        )

    fig.update_layout(
        title='Average Max Time vs Database Log Size',
        xaxis_title='Database Log Size (u + n)',
        yaxis_title='Average Max Time (seconds)',
        xaxis_type='log',
        legend_title='Scenario',
        hovermode='x unified'
    )

    fig.update_xaxes(showgrid=True, gridwidth=1, gridcolor='LightGray')
    fig.update_yaxes(showgrid=True, gridwidth=1, gridcolor='LightGray')
    output_file = f"{os.path.splitext(filename)[0]}_plot.html"
    fig.write_html(os.path.join('/mnt/c/Linda_Info/thesis_add/plots', output_file))
    print("Interactive plot saved as performance_plot.html")

def plot_avg_latency(results, filename):
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    colors = ['darkred','crimson', 'fuchsia',  'red','gold', 'cyan', 'aquamarine','blue', 'navy', 'olive','brown','purple','brown', 'gray',]   
    symbols = ['circle', 'square', 'diamond', 'cross', 'x', 'triangle-up', 'triangle-down']
    idx = 0
    for i, (subdir_name, result) in enumerate(results):
        for sc, data in result.items():
            x, y = zip(*sorted(data))
            color = colors[idx % len(colors)]
            fig.add_trace(
                go.Scatter(
                    x=x, 
                    y=y, 
                    mode='lines+markers',
                    name=f'{subdir_name} - {sc}',
                    line=dict(color=color, width=2),
                    marker=dict(symbol=symbols[i % len(symbols)], size=8)
                )
            )
            idx+=1

    fig.update_layout(
        title='Average Latency vs Log Database Size (All Files)',
        xaxis_title='Log Database  Size (u + n)',
        yaxis_title='Average Latency [s]',
        xaxis_type='log',
        legend_title='Subdirectory - Scenario',
        hovermode='closest'
    )

    fig.update_xaxes(showgrid=True, gridwidth=1, gridcolor='LightGray')
    fig.update_yaxes(showgrid=True, gridwidth=1, gridcolor='LightGray')
    
    output_file = f"{filename}_combined_plot_fin.html"
    fig.write_html(os.path.join('/mnt/c/Linda_Info/thesis_add/plots', output_file))
    print(f"Interactive plot saved as {output_file}")

def process_file_avg_latency(file_path):
    pattern = r'(\w+),(\d+),(\d+),"(\[[\d\., ]+\])"'
    result = {}

    with open(file_path, 'r') as file:
        next(file) 
        for line in file:
            match = re.match(pattern, line.strip())
            if match:
                sc, u, n, times_str = match.groups()
                times = json.loads(times_str)

                key = (sc, int(u), int(n))
                if key not in result:
                    result[key] = []
                result[key].extend(times) 

    final_result = {}
    for (sc, u, n), times in result.items():
        avg_time = sum(times) / len(times) if times else 0  
        if sc not in final_result:
            final_result[sc] = []
        final_result[sc].append((u + n, avg_time))  
    
    return final_result
def process_dir_avg_latency(dir_path):
    all_results = []

    for root, dirs, files in os.walk(dir_path):
        for file in files:
            file_path = os.path.join(root, file) 
            file_name = root.split('/')[-1]
            prop = file_name.split('_')[-1]     
            res = process_file_avg_latency(file_path)
            all_results.append((prop, res))  
    averages = {}
    for key, scenarios in all_results:
        for scenario, latencies in scenarios.items():
            for identifier, latency in latencies:
                combination_key = f"{key}|{scenario}|{identifier}"
                
                if combination_key not in averages:
                    averages[combination_key] = {'sum': 0, 'count': 0}
                
                averages[combination_key]['sum'] += latency
                averages[combination_key]['count'] += 1

    results = {}
    for combination_key in averages:
        total_sum = averages[combination_key]['sum']
        count = averages[combination_key]['count']
        average_latency = total_sum / count if count > 0 else 0
        
        key, scenario, identifier = combination_key.split('|')
        
        if key not in results:
            results[key] = {}
        if scenario not in results[key]:
            results[key][scenario] = []
        
        results[key][scenario].append((int(identifier), average_latency))
    print(results)
    max_ratio_difference, sc = calculate_max_ratio_difference(results)
    print(f"Maximum ratio difference: {max_ratio_difference:.6f} for sc {sc}")
    average_overhead = calculate_average_overhead(results)
    print(f"Average overhead: {average_overhead:.6f} seconds")
    # plot_avg_latency(all_results, "combined_results_avg_latency_multi")  # Call the plotting function  # Plot combined results
    plot_in_one_multiple(results, "latency_averages")


def calculate_max_ratio_difference(latency_data):
    max_difference = 0
    max_scenario = ""

    for scenario, instrumented_data in latency_data.items():
        if scenario == 'uninstrumented':
            continue 

        for sub_scenario, instrumented_values in instrumented_data.items():
            uninstrumented_values = latency_data['uninstrumented'].get(sub_scenario, [])
            
            uninstrumented_dict = dict(uninstrumented_values)

            for identifier, instrumented_latency in instrumented_values:
                uninstrumented_latency = uninstrumented_dict.get(identifier)
                
                if uninstrumented_latency is not None and uninstrumented_latency > 0:
                    ratio = instrumented_latency / uninstrumented_latency
                    difference = ratio - 1
                    if difference > max_difference:
                        max_difference = difference
                        max_scenario = f"{sub_scenario} (Identifier: {identifier})"

    return max_difference, max_scenario
def calculate_average_overhead(latency_data):
    total_overhead = 0
    count = 0

    for scenario, instrumented_data in latency_data.items():
        if scenario == 'uninstrumented':
            continue 

        for sub_scenario, instrumented_values in instrumented_data.items():
            uninstrumented_values = latency_data['uninstrumented'].get(sub_scenario, [])
            
            uninstrumented_dict = dict(uninstrumented_values)

            for identifier, instrumented_latency in instrumented_values:
                uninstrumented_latency = uninstrumented_dict.get(identifier)
                
                if uninstrumented_latency is not None and uninstrumented_latency > 0:
                    overhead = instrumented_latency - uninstrumented_latency
                    total_overhead += overhead
                    count += 1

    average_overhead = total_overhead / count if count > 0 else 0
    return average_overhead

# call this to output lots for each policy-scenario to return instrumentation/enforcement times
    #used to generate a formatted file containing the times
log_file_path = 'miniTwitter_case_study/logs/single_run_last'
output_file_path = 'logs/formatted/single_run_last'
extract_format_from_dir(log_file_path, output_file_path)
    #used to generate all the plots 
txt_file_path = 'miniTwitter_case_study/logs/formatted/single_run_last'
process_extracted_dir(txt_file_path)

# call this to output max latency graph
# max_latency_path = 'output/multi_runs'
# process_dir_max_latency(max_latency_path)

# call this to output average latency graph
# avg_latency_path = 'output/multi_runs'
# process_dir_avg_latency(avg_latency_path)

# # call this to output max latency of enforcer and instrumentation for each policy and scenario
# file_path = 'logs/formatted/single_run_fin'
# map = process_max_time_dir(file_path)
# print(map)
# PRACTICE SESSION FUNCTIONS


def get_practice_telemetry(session, session_type="FP1"):
    """
    Load and process practice session telemetry
    
    Args:
        session: Loaded FastF1 session object
        session_type: 'FP1', 'FP2', or 'FP3'
    
    Returns:
        Dict with practice session data and analysis
    """
    
    from src.lib.practice_analyzer import get_practice_session_data
    
    event_name = str(session).replace(" ", "_")
    cache_suffix = session_type.lower() 
    
    cache_file = f"{CACHE_DIR}/{event_name}_{cache_suffix}_analysis.pkl"
    
    # Check if cached
    if os.path.exists(cache_file):
        print(f"Loading cached {session_type} analysis from {cache_file}")
        with open(cache_file, 'rb') as f:
            return pickle.load(f)
    
    print(f"Analyzing {session_type} telemetry...")
    
    # Analyze practice session
    practice_data = get_practice_session_data(session, practice_type=session_type)
    
    os.makedirs(CACHE_DIR, exist_ok=True)
    with open(cache_file, 'wb') as f:
        pickle.dump(practice_data, f)
    
    print(f"Saved {session_type} analysis to cache")
    
    return practice_data


def get_lap_sequence_for_practice(session, driver_code: str):
    """
    Get detailed lap-by-lap sequence for a practice driver
    Includes tire compound, lap time, and position
    
    Args:
        session: FastF1 session
        driver_code: Driver code like 'VER', 'HAM', etc
    
    Returns:
        List of lap dicts with all telemetry
    """
    
    laps = session.laps.pick_driver(driver_code)
    
    lap_sequence = []
    
    for lap_num, lap in laps.iterrows():
        laptime = lap['LapTime']
        
        # Skip invalid laps
        if pd.isna(laptime) or laptime.total_seconds() > 500:
            continue
        
        lap_data = {
            'lap_number': lap_num,
            'driver_code': driver_code,
            'compound': lap['Compound'],
            'laptime_seconds': laptime.total_seconds(),
            'position': lap.get('Position', None),
            'pit_outtime': lap.get('PitOutTime', None),
            'pit_intime': lap.get('PitInTime', None),
            'sector1': lap.get('Sector1', None),
            'sector2': lap.get('Sector2', None),
            'sector3': lap.get('Sector3', None),
            'is_pit_lap': not pd.isna(lap.get('PitInTime', np.nan)) or not pd.isna(lap.get('PitOutTime', np.nan))
        }
        
        lap_sequence.append(lap_data)
    
    return lap_sequence


def compare_tire_compounds(session, compound1: str, compound2: str) -> Dict:
    """
    Compare performance between two tire compounds in practice session
    
    Args:
        session: FastF1 session
        compound1: First compound (e.g., 'SOFT')
        compound2: Second compound (e.g., 'MEDIUM')
    
    Returns:
        Dict with comparison metrics
    """
    
    laps = session.laps
    
    laps_c1 = laps[laps['Compound'] == compound1]
    laps_c2 = laps[laps['Compound'] == compound2]
    
    def calc_stats(laps_df):
        valid_times = []
        for _, lap in laps_df.iterrows():
            laptime = lap['LapTime']
            if not pd.isna(laptime) and laptime.total_seconds() < 500:
                valid_times.append(laptime.total_seconds())
        
        if not valid_times:
            return None
        
        return {
            'count': len(valid_times),
            'best': min(valid_times),
            'worst': max(valid_times),
            'avg': sum(valid_times) / len(valid_times),
            'median': sorted(valid_times)[len(valid_times)//2]
        }
    
    return {
        'compound1': compound1,
        'stats1': calc_stats(laps_c1),
        'compound2': compound2,
        'stats2': calc_stats(laps_c2),
        'drivers_tested': list(laps['Driver'].unique())
    }

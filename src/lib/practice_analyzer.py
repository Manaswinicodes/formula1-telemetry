"""
Practice session telemetry analysis and tracking
Handles tire progression, setup changes, and driver stint information
"""

from dataclasses import dataclass
from typing import List, Dict, Optional
import pandas as pd


@dataclass
class Tirestint:
  
    """Represents a stint with the same tire compound"""
  
    driver_code: str
    compound: str  
    lap_start: int
    lap_end: int
    lap_count: int
    avg_laptime: float
    best_laptime: float
    tire_age_start: int  
    
    def get_duration_seconds(self) -> float:
      
        """Get total stint duration in seconds"""
      
        return (self.lap_end - self.lap_start) * self.avg_laptime


@dataclass
class DriverPracticeInfo:
    """Contains practice session info for a single driver"""
    driver_code: str
    driver_number: int
    total_laps: int
    tire_stints: List[TireStint]
    setup_changes: List[int] 
    best_lap: float
    best_lap_tire: str
    mileage: int 


class PracticeAnalyzer:
  
    """Analyze and process practice session telemetry data"""
    
    def __init__(self, session):
        self.session = session
        self.drivers_info: Dict[str, DriverPracticeInfo] = {}
    
    def analyze_tire_strategy(self) -> Dict[str, DriverPracticeInfo]:
        """
        Analyze all drivers' tire usage and strategies
        Returns dict of {driver_code: DriverPracticeInfo}
        """
        
        all_drivers = self.session.drivers
        
        for driver_no in all_drivers:
            try:
                laps = self.session.laps.pick_drivers(driver_no)
                if laps.empty:
                    continue
                
                driver_code = laps.iloc[0]['Driver']
                
          
                tire_stints = self._extract_tire_stints(driver_code, laps)
                
    
                best_lap_row = laps.loc[laps['LapTime'].idxmin()]
                best_laptime = best_lap_row['LapTime'].total_seconds()
                best_tire = best_lap_row['Compound']
                
                total_laps = len(laps)
                mileage = total_laps * 4  
                
                setup_changes = self._detect_setup_changes(laps)
                
                driver_info = DriverPracticeInfo(
                    driver_code=driver_code,
                    driver_number=driver_no,
                    total_laps=total_laps,
                    tire_stints=tire_stints,
                    setup_changes=setup_changes,
                    best_lap=best_laptime,
                    best_lap_tire=best_tire,
                    mileage=mileage
                )
                
                self.drivers_info[driver_code] = driver_info
                
            except Exception as e:
                print(f"Error analyzing driver {driver_no}: {e}")
                continue
        
        return self.drivers_info
    
    def _extract_tire_stints(self, driver_code: str, laps_df: pd.DataFrame) -> List[TireStint]:
        """
        Extract tire stints (continuous use of same compound)
        
        Args:
            driver_code: Driver code (e.g., 'VER')
            laps_df: DataFrame of driver's laps
        
        Returns:
            List of TireStint objects
        """
        
        stints = []
        current_compound = None
        stint_start = 1
        stint_laps = []
        
        for idx, (lap_num, lap) in enumerate(laps_df.iterrows()):
            compound = lap['Compound']
            laptime = lap['LapTime']
            
            if pd.isna(laptime) or laptime.total_seconds() > 500:
                continue
            
            if compound != current_compound and current_compound is not None:

                if stint_laps:
                    avg_lap = sum(stint_laps) / len(stint_laps)
                    best_lap = min(stint_laps)
                    
                    stint = TireStint(
                        driver_code=driver_code,
                        compound=current_compound,
                        lap_start=stint_start,
                        lap_end=stint_start + len(stint_laps) - 1,
                        lap_count=len(stint_laps),
                        avg_laptime=avg_lap,
                        best_laptime=best_lap,
                        tire_age_start=0  
                    )
                    stints.append(stint)
             
                stint_start = lap_num
                stint_laps = []
            
            current_compound = compound
            stint_laps.append(laptime.total_seconds())
        
        if stint_laps and current_compound:
            avg_lap = sum(stint_laps) / len(stint_laps)
            best_lap = min(stint_laps)
            
            stint = TireStint(
                driver_code=driver_code,
                compound=current_compound,
                lap_start=stint_start,
                lap_end=stint_start + len(stint_laps) - 1,
                lap_count=len(stint_laps),
                avg_laptime=avg_lap,
                best_laptime=best_lap,
                tire_age_start=0
            )
            stints.append(stint)
        
        return stints
    
    def _detect_setup_changes(self, laps_df: pd.DataFrame) -> List[int]:
        """
        Detect potential setup changes by analyzing lap time drops
        A setup change typically causes a sudden improvement in lap time
        
        Returns:
            List of lap numbers where setup likely changed
        """
        
        setup_changes = []
        
        if len(laps_df) < 5:
            return setup_changes
        
        laptimes = []
        for idx, lap in laps_df.iterrows():
            laptime = lap['LapTime']
            if not pd.isna(laptime) and laptime.total_seconds() < 500:
                laptimes.append(laptime.total_seconds())
        
        for i in range(1, len(laptimes)):
            improvement = laptimes[i-1] - laptimes[i]
            if improvement > 0.5: 
                setup_changes.append(i + 1)  
        
        return setup_changes
    
    def get_tire_progression_by_driver(self, driver_code: str) -> List[Dict]:
        """
        Get lap-by-lap tire compound progression for a specific driver
        
        Returns:
            List of dicts: {lap_num, compound, laptime, position}
        """
        
        if driver_code not in self.drivers_info:
            return []
        
        driver_info = self.drivers_info[driver_code]
        progression = []
        
        driver_laps = self.session.laps.pick_drivers(driver_info.driver_number)
        
        for lap_num, lap in driver_laps.iterrows():
            laptime = lap['LapTime']
            if pd.isna(laptime) or laptime.total_seconds() > 500:
                continue
            
            progression.append({
                'lap': lap_num,
                'compound': lap['Compound'],
                'laptime': laptime.total_seconds(),
                'position': lap.get('Position', None)
            })
        
        return progression
    
    def get_tire_degradation_by_compound(self, compound: str) -> Dict[str, List]:
        """
        Analyze tire degradation patterns for a specific compound
        
        Returns:
            Dict with driver codes as keys and lap time progression as values
        """
        
        degradation_data = {}
        
        for driver_code, driver_info in self.drivers_info.items():
            for stint in driver_info.tire_stints:
                if stint.compound == compound:
                    
                    degradation_data[driver_code] = {
                        'avg_laptime': stint.avg_laptime,
                        'best_laptime': stint.best_laptime,
                        'laps_run': stint.lap_count
                    }
        
        return degradation_data


def get_practice_session_data(session, practice_type: str = "FP1"):
    """
    Main function to analyze a practice session
    
    Args:
        session: FastF1 session object
        practice_type: 'FP1', 'FP2', or 'FP3'
    
    Returns:
        Dict with analyzed data ready for visualization
    """
    
    analyzer = PracticeAnalyzer(session)
    drivers_info = analyzer.analyze_tire_strategy()
    
    practice_data = {
        'session_type': practice_type,
        'drivers': drivers_info,
        'analyzer': analyzer  
    }
    
    return practice_data

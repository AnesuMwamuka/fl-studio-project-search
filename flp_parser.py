import struct
import os
import logging
from typing import Dict, List, Optional, Tuple
from datetime import datetime

logger = logging.getLogger(__name__)

class FLPParser:
    """Parser for FL Studio project files (.flp)"""
    
    # FL Studio file format constants
    FLP_HEADER = b'FLhd'
    FLP_DATA = b'FLdt'
    
    # Event types (simplified subset)
    EVENT_TYPES = {
        0: 'byte',
        64: 'word',
        128: 'dword',
        192: 'text',
        208: 'data'
    }
    
    def __init__(self):
        self.reset()
    
    def reset(self):
        """Reset parser state"""
        self.project_data = {
            'title': '',
            'artist': '',
            'genre': '',
            'bpm': 120.0,
            'plugins': [],
            'samples': [],
            'channels': [],
            'patterns': []
        }
    
    def parse_file(self, filepath: str) -> Dict:
        """Parse an FL Studio project file"""
        self.reset()
        
        try:
            with open(filepath, 'rb') as f:
                # Check file header
                header = f.read(4)
                if header != self.FLP_HEADER:
                    raise ValueError("Not a valid FL Studio project file")
                
                # Read header length
                header_length = struct.unpack('<I', f.read(4))[0]
                
                # Read format version
                format_version = struct.unpack('<H', f.read(2))[0]
                logger.debug(f"FL Studio format version: {format_version}")
                
                # Skip rest of header
                f.seek(header_length + 8)
                
                # Check data chunk
                data_header = f.read(4)
                if data_header != self.FLP_DATA:
                    raise ValueError("Invalid FL Studio data chunk")
                
                # Read data length
                data_length = struct.unpack('<I', f.read(4))[0]
                
                # Parse events
                self._parse_events(f, data_length)
                
        except Exception as e:
            logger.error(f"Error parsing {filepath}: {e}")
            raise
        
        return self.project_data
    
    def _parse_events(self, f, data_length: int):
        """Parse FL Studio events from data chunk"""
        bytes_read = 0
        
        while bytes_read < data_length:
            try:
                # Read event header
                event_byte = f.read(1)
                if not event_byte:
                    break
                
                event_id = ord(event_byte)
                bytes_read += 1
                
                # Determine event type and data length
                event_type = event_id & 0xC0  # Top 2 bits
                event_sub_id = event_id & 0x3F  # Bottom 6 bits
                
                if event_type == 192:  # Text event
                    # Read length
                    length_byte = f.read(1)
                    if not length_byte:
                        break
                    
                    length = ord(length_byte)
                    bytes_read += 1
                    
                    # Read text data
                    if length > 0:
                        text_data = f.read(length).decode('utf-8', errors='ignore')
                        bytes_read += length
                        self._process_text_event(event_sub_id, text_data)
                
                elif event_type == 208:  # Data event
                    # Read length (variable length encoding)
                    length = self._read_varint(f)
                    bytes_read += self._varint_size(length)
                    
                    # Read data
                    if length > 0:
                        data = f.read(length)
                        bytes_read += length
                        self._process_data_event(event_sub_id, data)
                
                elif event_type == 128:  # DWORD event
                    dword_data = f.read(4)
                    if len(dword_data) == 4:
                        value = struct.unpack('<I', dword_data)[0]
                        bytes_read += 4
                        self._process_dword_event(event_sub_id, value)
                
                elif event_type == 64:  # WORD event
                    word_data = f.read(2)
                    if len(word_data) == 2:
                        value = struct.unpack('<H', word_data)[0]
                        bytes_read += 2
                        self._process_word_event(event_sub_id, value)
                
                else:  # BYTE event
                    # Event data is in the sub_id
                    self._process_byte_event(event_sub_id, event_sub_id)
                
            except Exception as e:
                logger.warning(f"Error parsing event at position {bytes_read}: {e}")
                break
    
    def _read_varint(self, f) -> int:
        """Read variable-length integer"""
        result = 0
        shift = 0
        while True:
            byte_data = f.read(1)
            if not byte_data:
                break
            byte_val = ord(byte_data)
            result |= (byte_val & 0x7F) << shift
            if (byte_val & 0x80) == 0:
                break
            shift += 7
        return result
    
    def _varint_size(self, value: int) -> int:
        """Calculate size of varint encoding"""
        size = 1
        while value >= 0x80:
            size += 1
            value >>= 7
        return size
    
    def _process_text_event(self, event_id: int, text: str):
        """Process text events"""
        # Common text event IDs (simplified)
        if event_id == 2:  # Title
            self.project_data['title'] = text
        elif event_id == 3:  # Comment/Artist
            self.project_data['artist'] = text
        elif event_id == 4:  # Genre
            self.project_data['genre'] = text
        elif event_id == 13:  # Plugin name
            self.project_data['plugins'].append({
                'name': text,
                'type': 'Unknown',
                'preset': '',
                'channel': len(self.project_data['plugins'])
            })
        elif event_id == 35:  # Sample filename
            self.project_data['samples'].append({
                'name': os.path.basename(text),
                'path': text,
                'type': os.path.splitext(text)[1].lower().lstrip('.'),
                'channel': len(self.project_data['samples']),
                'is_loop': 'loop' in text.lower()
            })
    
    def _process_data_event(self, event_id: int, data: bytes):
        """Process data events"""
        # Most data events are complex binary structures
        # For now, we'll handle basic ones
        pass
    
    def _process_dword_event(self, event_id: int, value: int):
        """Process DWORD events"""
        if event_id == 1:  # Tempo
            self.project_data['bpm'] = value / 1000.0  # FL Studio stores BPM * 1000
    
    def _process_word_event(self, event_id: int, value: int):
        """Process WORD events"""
        pass
    
    def _process_byte_event(self, event_id: int, value: int):
        """Process BYTE events"""
        pass

def parse_flp_file(filepath: str) -> Dict:
    """Convenience function to parse an FLP file"""
    parser = FLPParser()
    return parser.parse_file(filepath)

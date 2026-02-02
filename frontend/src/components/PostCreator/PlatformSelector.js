import React, { useState, useEffect, useContext } from 'react';
import { Box, Typography, FormControlLabel, Checkbox, Paper, Alert } from '@mui/material';
import YouTubeIcon from '@mui/icons-material/YouTube';
import InstagramIcon from '@mui/icons-material/Instagram';
import FacebookIcon from '@mui/icons-material/Facebook';
import LinkedInIcon from '@mui/icons-material/LinkedIn';
import AuthContext from '../../contexts/AuthContext'; // Assuming AuthContext provides user info

const platformIcons = {
  youtube: <YouTubeIcon sx={{ color: '#FF0000' }} />,
  instagram: <InstagramIcon sx={{ color: '#E4405F' }} />,
  facebook: <FacebookIcon sx={{ color: '#1877F2' }} />,
  linkedin: <LinkedInIcon sx={{ color: '#0A66C2' }} />,
};

const availablePlatforms = [
  { id: 'youtube', name: 'YouTube' },
  { id: 'instagram', name: 'Instagram' },
  { id: 'facebook', name: 'Facebook' },
  { id: 'linkedin', name: 'LinkedIn' },
];

const PlatformSelector = ({ onPlatformsChange }) => {
  const { user } = useContext(AuthContext); // Get user from AuthContext
  const [selectedPlatforms, setSelectedPlatforms] = useState([]);
  const [connectedPlatforms, setConnectedPlatforms] = useState([]);
  const [loadingConnected, setLoadingConnected] = useState(true);
  const [errorConnected, setErrorConnected] = useState(null);

  useEffect(() => {
    // In a real app, you'd fetch connected platforms from your backend here
    // For now, simulate fetching based on user object or a placeholder
    const fetchConnectedPlatforms = async () => {
      if (!user) {
        setConnectedPlatforms([]);
        setLoadingConnected(false);
        return;
      }
      try {
        // Example: Replace with actual API call to get user's connected platforms
        // const response = await axios.get('/api/user/connected-platforms');
        // setConnectedPlatforms(response.data.platforms.map(p => p.id));
        
        // Placeholder: Assume all are connected for now if user exists
        setConnectedPlatforms(availablePlatforms.map(p => p.id));
        setErrorConnected(null);
      } catch (err) {
        setErrorConnected("Failed to load connected platforms.");
        setConnectedPlatforms([]);
      } finally {
        setLoadingConnected(false);
      }
    };

    fetchConnectedPlatforms();
  }, [user]);

  const handleChange = (event) => {
    const { name, checked } = event.target;
    let newSelectedPlatforms;

    if (checked) {
      newSelectedPlatforms = [...selectedPlatforms, name];
    } else {
      newSelectedPlatforms = selectedPlatforms.filter((platform) => platform !== name);
    }
    setSelectedPlatforms(newSelectedPlatforms);
    onPlatformsChange(newSelectedPlatforms);
  };

  return (
    <Box>
      <Typography variant="h6" gutterBottom>Select Platforms</Typography>
      <Paper variant="outlined" sx={{ p: 2 }}>
        {loadingConnected ? (
          <Typography>Loading connected platforms...</Typography>
        ) : errorConnected ? (
          <Alert severity="error">{errorConnected}</Alert>
        ) : (
          availablePlatforms.map((platform) => {
            const isConnected = connectedPlatforms.includes(platform.id);
            return (
              <FormControlLabel
                key={platform.id}
                control={
                  <Checkbox
                    icon={platformIcons[platform.id]}
                    checkedIcon={platformIcons[platform.id]}
                    checked={selectedPlatforms.includes(platform.id)}
                    onChange={handleChange}
                    name={platform.id}
                    disabled={!isConnected} // Disable if not connected
                  />
                }
                label={
                  <Box display="flex" alignItems="center">
                    <Typography>{platform.name}</Typography>
                    {!isConnected && (
                      <Typography variant="caption" color="error" ml={1}>
                        (Not Connected)
                      </Typography>
                    )}
                  </Box>
                }
              />
            );
          })
        )}
      </Paper>
      {!user && (
        <Alert severity="warning" sx={{ mt: 2 }}>
          You must be logged in to connect and select platforms.
        </Alert>
      )}
    </Box>
  );
};

export default PlatformSelector;
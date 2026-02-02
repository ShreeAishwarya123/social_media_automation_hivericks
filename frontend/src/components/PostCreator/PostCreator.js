import React, { useState, useContext } from 'react';
import { Box, Typography, TextField, Button, CircularProgress, Alert, Container, Grid, Paper } from '@mui/material';
import ContentUploader from './ContentUploader';
import PlatformSelector from './PlatformSelector';
import AuthContext from '../../contexts/AuthContext';
import { useSnackbar } from 'notistack';
import axios from 'axios'; // Assuming axios is configured for API calls

const PostCreator = () => {
  const { user, token } = useContext(AuthContext);
  const { enqueueSnackbar } = useSnackbar();

  const [caption, setCaption] = useState('');
  const [selectedFile, setSelectedFile] = useState(null);
  const [selectedPlatforms, setSelectedPlatforms] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const handleFileChange = (file) => {
    setSelectedFile(file);
  };

  const handlePlatformsChange = (platforms) => {
    setSelectedPlatforms(platforms);
  };

  const handlePost = async () => {
    if (!user || !token) {
      enqueueSnackbar('You must be logged in to create a post.', { variant: 'error' });
      return;
    }
    if (!caption && !selectedFile) {
      enqueueSnackbar('Please provide content or upload a file.', { variant: 'warning' });
      return;
    }
    if (selectedPlatforms.length === 0) {
      enqueueSnackbar('Please select at least one platform.', { variant: 'warning' });
      return;
    }

    setLoading(true);
    setError(null);

    const formData = new FormData();
    formData.append('content', caption);
    formData.append('platforms', JSON.stringify(selectedPlatforms)); // Send as JSON string
    formData.append('content_type', selectedFile ? (selectedFile.type.startsWith('image') ? 'image' : 'video') : 'text');
    if (selectedFile) {
      formData.append('media_file', selectedFile);
    }
    // You might want to add title, description, tags for YouTube if needed from UI

    try {
      const response = await axios.post('/api/posts', formData, {
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'multipart/form-data', // Axios handles this automatically with FormData
        },
      });
      enqueueSnackbar('Post created and publishing started!', { variant: 'success' });
      // Optionally clear form
      setCaption('');
      setSelectedFile(null);
      setSelectedPlatforms([]); // Consider if you want to clear this
    } catch (err) {
      console.error('Error creating post:', err);
      setError(err.response?.data?.detail || 'Failed to create post.');
      enqueueSnackbar(err.response?.data?.detail || 'Failed to create post.', { variant: 'error' });
    } finally {
      setLoading(false);
    }
  };

  return (
    <Container maxWidth="md" sx={{ mt: 4, mb: 4 }}>
      <Typography variant="h4" gutterBottom>Create New Post</Typography>
      <Paper elevation={3} sx={{ p: 4 }}>
        {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}
        
        <Grid container spacing={3}>
          <Grid item xs={12}>
            <TextField
              label="Post Caption"
              multiline
              rows={4}
              fullWidth
              variant="outlined"
              value={caption}
              onChange={(e) => setCaption(e.target.value)}
              sx={{ mb: 3 }}
            />
          </Grid>
          <Grid item xs={12}>
            <ContentUploader onFileChange={handleFileChange} />
          </Grid>
          <Grid item xs={12}>
            <PlatformSelector onPlatformsChange={handlePlatformsChange} />
          </Grid>
          <Grid item xs={12}>
            <Button
              variant="contained"
              color="primary"
              fullWidth
              onClick={handlePost}
              disabled={loading || (!caption && !selectedFile) || selectedPlatforms.length === 0}
              startIcon={loading ? <CircularProgress size={20} color="inherit" /> : null}
            >
              {loading ? 'Posting...' : 'Create & Post'}
            </Button>
          </Grid>
        </Grid>
      </Paper>
    </Container>
  );
};

export default PostCreator;
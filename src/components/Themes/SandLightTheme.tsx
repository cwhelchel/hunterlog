import { ThemeOptions } from "@mui/material";

// Warm paper / sand tones, easy on the eyes
// Serif headings, slightly rounded, understated buttons

export const SandLightTheme = (): ThemeOptions => ({
    palette: {
        mode: 'light',
        primary: { main: '#a0522d' },
        secondary: { main: '#3f6b5a' },
        background: { default: '#f5efe3', paper: '#fffaf0' },
        text: { primary: '#2b2118', secondary: '#6b5d4d' },
        alert: {
            main: '#d98e04',
            light: '#e8ab3a',
            dark: '#9a6400',
            contrastText: '#241600',
        },
        timeNew: { main: '#3d7a3d' },
        timeOld: { main: '#a63232' },
        timeAging: { main: '#b8860b' },
        timeBrandNew: { main: '#5a9e1a' },
        alertBackground: { default: '#f5efe3', paper: '#f0daaf' },
        newRefRowBg: { main: '#25067180' },
        newRefRowBgHighlight: { main: '#9e42b0' },
        newRefBadge: { main: '#ec7a7a' },
        newBandBadge: { main: '#aacc11' },
    },
    typography: {
        fontFamily: '"Inter", "Roboto", "Helvetica", "Arial", sans-serif',
        h2: { fontFamily: '"Georgia", "Times New Roman", serif', fontSize: '1.9rem', fontWeight: 600, letterSpacing: '-0.01em' },
        button: { textTransform: 'none', fontWeight: 600 },
    },
    shape: {
        borderRadius: 6,
    },
    components: {
        MuiButton: {
            defaultProps: {
                disableElevation: true,
            },
            styleOverrides: {
                root: {
                    padding: '8px 18px',
                },
            },
        },
        MuiCard: {
            styleOverrides: {
                root: ({ theme }) => ({
                    border: `1px solid ${theme.palette.divider}`,
                    boxShadow: 'none',
                    backgroundColor: theme.palette.background.paper,
                }),
            },
        },
    },
});

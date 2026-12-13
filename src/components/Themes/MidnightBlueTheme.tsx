import { ThemeOptions } from "@mui/material";

/* ------------------------------ DARK THEMES ------------------------------ */
// Navy/slate with a light blue accent and purple highlights (matches the screenshot)
// Softer, rounder look with sentence-case buttons

export const MidnightBlueTheme = (): ThemeOptions => ({
    palette: {
        mode: 'dark',
        primary: { main: '#213cd3' },
        secondary: { main: '#9640cc' },
        background: { default: '#131b2b', paper: '#020a1b' },
        text: { primary: '#e8eefc', secondary: '#9fb0d0' },
        success: { main: '#2e9e5b', contrastText: '#cccccc' }, //2e9e5b
        alert: {
            main: '#F2C94C',
            light: '#F5D77A',
            dark: '#B8942F',
            contrastText: '#2a2105',
        },
        timeNew: { main: '#2e9e5b' },
        timeOld: { main: '#e5534b' },
        timeAging: { main: '#e0a526' },
        timeBrandNew: { main: '#5cf28a' },
        alertBackground: { default: '#070d8b', paper: '#140b57' },
        newRefRowBg: { main: '#25067180' },
        newRefRowBgHighlight: { main: '#9e42b0' },
        newRefBadge: { main: '#ec7a7a' },
        newBandBadge: { main: '#bf821f' },
    },
    typography: {
        fontFamily: '"Inter", "Roboto", "Helvetica", "Arial", sans-serif',
        h2: { fontSize: '1.75rem', fontWeight: 600, letterSpacing: '-0.02em' },
        button: { textTransform: 'none', fontWeight: 600, letterSpacing: '0.01em' },
    },
    shape: {
        borderRadius: 8,
    },
    components: {
        MuiButton: {
            defaultProps: {
                disableElevation: true,
            },
            styleOverrides: {
                root: {
                    padding: '8px 20px',
                    borderRadius: 2, // pill buttons
                },
            },
        },
        MuiPaper: {
            styleOverrides: {
                root: { backgroundImage: 'none' }, // removes MUI's dark-mode elevation tint
            },
        },
        MuiCard: {
            styleOverrides: {
                root: ({ theme }) => ({
                    border: `1px solid ${theme.palette.divider}`,
                    boxShadow: '0 4px 16px rgba(0, 0, 0, 0.35)',
                }),
            },
        },
        MuiAlert: {
            styleOverrides: {
                filledSuccess: ({ theme }) => ({
                    // force the filled alerts to honor contrastText color
                    color: theme.palette.success.contrastText,
                }),
            },
        },
    },
});

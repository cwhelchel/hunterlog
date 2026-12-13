import { ThemeOptions } from "@mui/material";

/* ------------------------------ LIGHT THEMES ----------------------------- */
// Clean white with the same green as the default dark theme
// Closest to the default layout, with a light shadow on cards

export const ClassicLightTheme = (): ThemeOptions => ({
    palette: {
        mode: 'light',
        primary: { main: '#007A27' },
        secondary: { main: '#7e0e5b' },
        background: { default: '#f4f6f4', paper: '#ffffff' },
        text: { primary: '#1a1f1a', secondary: '#555c55' },
        alert: {
            main: '#aa9a0d',
            light: '#E9DB5D',
            dark: '#A29415',
            contrastText: '#242105',
        },
        timeNew: { main: '#2e7d32' },
        timeOld: { main: '#b22222' },
        timeAging: { main: '#b8860b' },
        timeBrandNew: { main: '#4caf00' },
        alertBackground: { default: '#e6f8e0', paper: '#719774' },
        newRefRowBg: { main: '#25067180' },
        newRefRowBgHighlight: { main: '#9e42b0' },
        newRefBadge: { main: '#ec7a7a' },
        newBandBadge: { main: '#aacc11' },
    },
    typography: {
        fontFamily: '"Inter", "Roboto", "Helvetica", "Arial", sans-serif',
        h2: { fontSize: '1.75rem', fontWeight: 500, letterSpacing: '-0.02em' },
        button: { textTransform: 'uppercase', fontWeight: 600 },
    },
    shape: {
        borderRadius: 4,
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
                    boxShadow: '0 1px 3px rgba(0, 0, 0, 0.08)',
                }),
            },
        },
    },
});
